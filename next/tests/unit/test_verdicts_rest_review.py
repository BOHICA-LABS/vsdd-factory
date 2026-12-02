"""``vsdd review show`` and ``vsdd review prepare`` through the dispatcher
and the launcher (plan widen wave-2 verdicts-rest.md 3.5, rows 1 to 8)."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

from vsdd.state.steps import store_step

from . import story_ready, verdicts_rest_fixtures as support
from tests.tool_path import with_uv
from vsdd.state import runs

SUBJECT = "S-9.01"
PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"

WALLED_KEY = "holdout/HS-001.md#3: two readings"
WALLED = {
    "key": WALLED_KEY,
    "title": "Ambiguous clause",
    "severity": "high",
    "category": "code",
    "scope": "unit",
    "owner": "product-owner",
    "location": {"path": ".factory/holdout/HS-001.md"},
    "spec_ref": "BC-1.00.001",
    "repro": "vsdd gate wave",
    "observed": "Two readings.",
    "expected": "One.",
}


def _vsdd(root, *args, environ=None):
    """One dispatcher run with ``$HOME`` outside the project: the root walk
    stops below home."""
    return story_ready.run_vsdd(
        root, *args, environ={"HOME": str(root.parent), **(environ or {})}
    )


def _git(root, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True)
    return proc.stdout.strip()


def _commit(tree, message="work") -> str:
    (tree / "work.txt").write_text(f"{message}\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", message)
    return _git(tree, "rev-parse", "HEAD")


def _ready(tmp_path, story: str = SUBJECT):
    root = story_ready.make_project(tmp_path, story=story)
    base = _git(root, "rev-parse", "develop")
    tree = root / ".worktrees" / story
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "-b", f"story/{story}", str(tree), base],
        check=True, capture_output=True,
    )
    run = runs.run_open(root, workflow="story", cycle="c-1", session="sess", subject=story)

    from vsdd.state import cycles

    cycles.closure_update(
        root, "c-1", "story", story, lambda record: record.setdefault("delivery", {}).update(
            {"base": base, "head": _git(tree, "rev-parse", "HEAD")}
        )
    )
    return root, tree, base, run["id"]


def _walled_pass(root, run, head, pass_=1):
    store_step(
        root,
        {
            "step": {"run": run, "workflow": "story", "name": f"review-a-l1-p{pass_}",
                     "subject": SUBJECT, "attempt": 1, "method": "review-story-diff",
                     "loop": 1, "pass": pass_},
            "status": "done", "summary": "", "head": head,
            "data": {
                "reviewed_sha": head,
                "findings": [dict(WALLED)],
                "claim_checks": [],
                "coverage": [{"item": "AC-1", "state": "checked", "note": ""}],
            },
        },
        "vsdd-factory:adversary",
        head,
    )


def test_show(tmp_path):
    """Row 1: a stored pass renders; the walled finding is summarised to its
    walled key unless the reader may see it."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    _walled_pass(root, run, head)
    code, out, err = _vsdd(root, "review", "show", SUBJECT, "--json")
    assert code == 0, (out, err)
    import json

    reply = json.loads(out)
    assert reply["ok"] is True
    assert reply["unit"] == SUBJECT
    assert reply["perimeter"] == "story"
    assert reply["walled"] == 1
    assert reply["walled_shown"] is False
    digest = hashlib.sha256(WALLED_KEY.encode("utf-8")).hexdigest()[:12]
    keys = [entry["key"] for entry in reply["verdict"]["blocking"]]
    assert keys == [f"walled:{digest}"]


def test_walled_shown(tmp_path):
    """Row 2: in a terminal without a caller key, and with the flag from a
    caller whose wall allows holdout, the full form shows."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    _walled_pass(root, run, head)
    code, out, err = _vsdd(root, "review", "show", SUBJECT, "--include-walled", "--json")
    assert code == 0, (out, err)
    import json

    reply = json.loads(out)
    assert reply["walled_shown"] is True
    assert WALLED in reply["verdict"]["blocking"]

    # A product-owner caller: its wall row denies no holdout read.
    key = support.agent_caller(root, "vsdd-factory:product-owner")
    code, out, err = _vsdd(
        root, "review", "show", SUBJECT, "--include-walled", "--json", environ={"VSDD_CALLER": key}
    )
    assert code == 0, (out, err)
    reply = json.loads(out)
    assert reply["walled_shown"] is True
    assert WALLED in reply["verdict"]["blocking"]


def test_walled_denied(tmp_path):
    """Row 7 and M1: the flag from a caller whose wall denies holdout stays
    summarised and says so, word for word, beside the rendered findings and
    in the JSON's ``notice``."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    _walled_pass(root, run, head)
    key = support.agent_caller(root, "vsdd-factory:implementer")
    code, out, err = _vsdd(
        root, "review", "show", SUBJECT, "--include-walled", "--json", environ={"VSDD_CALLER": key}
    )
    assert code == 0, (out, err)
    import json

    reply = json.loads(out)
    assert reply["walled_shown"] is False
    digest = hashlib.sha256(WALLED_KEY.encode("utf-8")).hexdigest()[:12]
    keys = [entry["key"] for entry in reply["verdict"]["blocking"]]
    assert keys == [f"walled:{digest}"]
    # The JSON carries the why in ``notice`` (review-show.md's key list).
    assert "vsdd review show: --include-walled shows walled findings only" in reply["notice"]

    # No marker with standard input a terminal is the person's path: shown.
    code, out, err = _vsdd(
        root,
        "review",
        "show",
        SUBJECT,
        "--include-walled",
        "--json",
        )
    assert code == 0, (out, err)
    reply = json.loads(out)
    assert reply["walled_shown"] is True
    assert reply["notice"] == ""

    # The M1 line, without --json, is printed after the findings: the walled
    # entry holds its walled line, the M1 text follows it.
    code, out, err = _vsdd(
        root, "review", "show", SUBJECT, "--include-walled", environ={"VSDD_CALLER": key}
    )
    assert "vsdd review show: --include-walled shows walled findings only" in out
    assert f"vsdd review show {SUBJECT} --include-walled" in out
    assert f"- walled:{digest} [high] details are inside the holdout wall" in out
    assert out.index("Findings of ") < out.index("details are inside the holdout wall")


def test_show_lines(tmp_path):
    """Without --json the findings render as lines: the walled one summarised
    in the promised shape, and in full when the reader may see it."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    _walled_pass(root, run, head)
    digest = hashlib.sha256(WALLED_KEY.encode("utf-8")).hexdigest()[:12]

    code, out, err = _vsdd(root, "review", "show", SUBJECT)
    assert code == 0, (out, err)
    assert f"Findings of {SUBJECT}:" in out
    assert f"- walled:{digest} [high] details are inside the holdout wall" in out
    assert "Ambiguous clause" not in out

    code, out, err = _vsdd(root, "review", "show", SUBJECT, "--include-walled")
    assert code == 0, (out, err)
    assert f"- {WALLED_KEY} [high] Ambiguous clause" in out
    assert "details are inside the holdout wall" not in out


OPEN_HIGH = {
    "key": "code:open-high", "title": "High one", "severity": "high",
    "category": "code", "scope": "unit", "owner": "implementer",
    "location": {"path": "src/module.py", "line_start": 1, "line_end": 2},
    "spec_ref": "BC-1.00.001", "repro": "gate green", "observed": "o", "expected": "e",
}
OPEN_LOW = dict(OPEN_HIGH, key="code:open-low", title="Low one", severity="low")


def test_show_render_none(tmp_path):
    """A unit with nothing open renders ``- none.`` under the heading, no
    sub-heading beside it (commands/review-show.md's layout)."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    support.store_pass(root, run, head, SUBJECT)
    code, out, err = _vsdd(root, "review", "show", SUBJECT)
    assert code == 0, (out, err)
    assert f"Findings of {SUBJECT}:" in out
    assert "- none." in out
    for heading in ("Blocking:", "Advisory:", "Deferred:"):
        assert heading not in out, (heading, out)


def test_show_render_sections(tmp_path):
    """One blocking and one advisory finding render under their own
    sub-headings, blocking first (WR-verdicts-rest-C1-3)."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    support.store_pass(root, run, head, SUBJECT, findings=[dict(OPEN_HIGH), dict(OPEN_LOW)])
    code, out, err = _vsdd(root, "review", "show", SUBJECT)
    assert code == 0, (out, err)
    assert "Blocking:" in out and "Advisory:" in out, out
    high_at = out.index("- code:open-high [high] High one")
    low_at = out.index("- code:open-low [low] Low one")
    assert out.index("Findings of ") < out.index("Blocking:") < high_at
    assert high_at < out.index("Advisory:") < low_at


def test_show_render_notice_last(tmp_path):
    """The notice is the last line of the plain output, after the findings
    (WR-verdicts-rest-C1-3)."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    _walled_pass(root, run, head)
    key = support.agent_caller(root, "vsdd-factory:implementer")
    code, out, err = _vsdd(
        root, "review", "show", SUBJECT, "--include-walled", environ={"VSDD_CALLER": key}
    )
    assert code == 0, (out, err)
    lines = [line for line in out.splitlines() if line.strip()]
    assert len(lines) > 2, out
    assert lines[-1].startswith("vsdd review show: --include-walled shows walled findings only")
    assert lines[-1].endswith(f"vsdd review show {SUBJECT} --include-walled")
    assert out.index("Findings of ") < out.index("details are inside the holdout wall")
    assert out.index("- walled:") < out.index("vsdd review show: --include-walled")


def test_walled_paths(tmp_path, monkeypatch):
    """The denials of ``_walled_shown`` (5.4): not a terminal and no caller
    key; a spike-row caller; a caller key with no marker; an unreadable wall
    table."""
    import io

    import vsdd.cli.dispatch as dispatch
    from vsdd.hooks import policy

    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    _walled_pass(root, run, head)

    def show(*tokens, tty=True, environ=None):
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(
            ["-C", str(root), "review", "show", *tokens],
            stdout=out, stderr=err, stdin_tty=tty,
            environ={"HOME": str(root.parent), **(environ or {})},
        )
        import json

        return code, json.loads(out.getvalue()), err.getvalue()

    # No caller key and standard input not a terminal: denied.
    code, reply, err = show(SUBJECT, "--include-walled", "--json", tty=False)
    assert code == 0, err
    assert reply["walled_shown"] is False

    # A spike-row caller is denied even with the flag.
    key = support.agent_caller(root, "vsdd-factory:spike-runner")
    code, reply, err = show(
        SUBJECT, "--include-walled", "--json", environ={"VSDD_CALLER": key}
    )
    assert code == 0, err
    assert reply["walled_shown"] is False

    # A caller key whose marker is gone: denied.
    code, reply, err = show(
        SUBJECT, "--include-walled", "--json", environ={"VSDD_CALLER": "ffff0000ffff0000"}
    )
    assert code == 0, err
    assert reply["walled_shown"] is False

    # An unreadable wall table is denied (fail closed).
    key = support.agent_caller(root, "vsdd-factory:product-owner")
    def broken():
        raise policy.PolicyInvalid("unreadable")

    monkeypatch.setattr(policy, "tables", broken)
    code, reply, err = show(
        SUBJECT, "--include-walled", "--json", environ={"VSDD_CALLER": key}
    )
    assert code == 0, err
    assert reply["walled_shown"] is False
    assert "--include-walled shows walled findings only" in reply["notice"]

    # A spike row is denied even when its read_deny denies no holdout (the
    # shipped spike-runner row also denies holdout, so the stub is what can
    # reach the guard alone).
    class _SpikeRow:
        spike = True

        def get(self, key, default=None):
            return [] if key == "read_deny" else default

    class _SpikeTable:
        def row(self, agent_type):
            return _SpikeRow()

    monkeypatch.setattr(policy, "tables", lambda: _SpikeTable())
    code, reply, err = show(
        SUBJECT, "--include-walled", "--json", environ={"VSDD_CALLER": key}
    )
    assert code == 0, err
    assert reply["walled_shown"] is False, reply


def test_show_paths(tmp_path):
    """A bare workflow is a unit; every answer of 3.5 carries its keys; the
    Refuse label appears once; a gone story artifact is a Refuse."""
    import json

    root, tree, base, run = _ready(tmp_path)

    for unit in ("plan", "wave", "wave.W-01"):
        code, out, err = _vsdd(root, "review", "show", unit, "--json")
        assert code == 1, (unit, out, err)
        reply = json.loads(out)
        assert reply["ok"] is False
        assert f"no review pass is stored here for {unit}" in reply["error"]
        for key in (
            "unit", "workflow", "subject", "perimeter", "verdict", "walled",
            "walled_shown", "skipped", "problems", "notice", "error",
        ):
            assert key in reply, (unit, key)

    # A refusal is labelled once by the dispatcher, not twice by the message.
    code, out, err = _vsdd(root, "review", "show", "../x")
    assert code == 2
    assert err.count("vsdd review show:") == 1, err

    # Records present and the story file gone: a Refuse, not a crash.
    support.store_pass(root, run, _commit(tree), SUBJECT)
    story = root / ".factory" / "stories" / "E-9" / f"{SUBJECT}.md"
    story.unlink()
    code, out, err = _vsdd(root, "review", "show", SUBJECT)
    assert code == 2
    assert "internal error" not in err, err


def test_show_refused(tmp_path):
    """Row 7: no stored pass answers exit 1 with M2; an unsafe unit exits 2."""
    root, tree, base, run = _ready(tmp_path)
    code, out, err = _vsdd(root, "review", "show", "S-9.99", "--json")
    assert code == 1
    import json

    reply = json.loads(out)
    assert reply["ok"] is False
    assert "no review pass is stored here for S-9.99" in reply["error"]
    assert reply["verdict"]["passes"] == 0

    code, out, err = _vsdd(root, "review", "show", "../x")
    assert code == 2
    code, out, err = _vsdd(root, "review", "show", "a b")
    assert code == 2

    # A corrupt record refuses loudly at exit 2.
    support.store_pass(root, run, _commit(tree), SUBJECT)
    record_dir = root / ".factory" / "local" / "runs" / run / "steps" / "story" / SUBJECT
    victim = sorted(record_dir.glob("*.json"))[0]
    victim.write_text("{not json", encoding="utf-8")
    code, out, err = _vsdd(root, "review", "show", SUBJECT)
    assert code == 2


def test_launcher(tmp_path):
    """Row 1 through ``bin/vsdd``, the shipped launcher."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    support.store_pass(root, run, head, SUBJECT)
    launcher = PLUGIN / "bin" / "vsdd"
    assert launcher.is_file()
    environ = {"HOME": str(root.parent), "PATH": with_uv("/usr/bin:/bin"), "TERM": "dumb"}
    proc = subprocess.run(
        [str(launcher), "-C", str(root), "review", "show", SUBJECT, "--json"],
        capture_output=True, text=True, env=environ,
    )
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    assert '"perimeter": "story"' in proc.stdout


def test_prepare(tmp_path):
    """Row 3: ``code`` writes the story's patch; ``diff`` the on-demand one;
    another lens returns only the report path."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    code, out, err = _vsdd(root, "review", "prepare", "code", SUBJECT, "--json")
    assert code == 0, (out, err)
    import json

    reply = json.loads(out)
    assert reply["lens"] == "code" and reply["agent"] == "adversary"
    assert reply["method"] == "review-story-diff"
    assert reply["base"] == base and reply["head"] == head
    assert Path(reply["patch"]).is_file()
    assert reply["report"].startswith(".factory/reviews/")
    assert reply["error"] == ""

    code, out, err = _vsdd(root, "review", "prepare", "diff", base, "--json")
    assert code == 0, (out, err)
    reply = json.loads(out)
    assert reply["method"] == "review-diff"
    assert Path(reply["patch"]).is_file()
    assert reply["base"] == base and reply["head"]

    code, out, err = _vsdd(root, "review", "prepare", "diff", "--json")
    assert code == 0, (out, err)
    reply = json.loads(out)
    assert reply["base"] and Path(reply["patch"]).is_file()

    code, out, err = _vsdd(root, "review", "prepare", "security", "--json")
    assert code == 0, (out, err)
    reply = json.loads(out)
    assert reply["agent"] == "security-reviewer" and reply["method"] == "security-review"
    assert reply["patch"] == "" and reply["report"].startswith(".factory/reviews/")


def test_prepare_refused(tmp_path):
    """Row 8: an unknown lens, a missing target, a surplus target, and a base
    that is no commit."""
    root, tree, base, run = _ready(tmp_path)
    code, out, err = _vsdd(root, "review", "prepare", "bogus")
    assert code == 2
    code, out, err = _vsdd(root, "review", "prepare", "code")
    assert code == 2
    code, out, err = _vsdd(root, "review", "prepare", "security", "S-9.01")
    assert code == 2
    code, out, err = _vsdd(
        root, "review", "prepare", "code", "S-9.99", "--json"
    )
    assert code == 1
    import json

    reply = json.loads(out)
    assert reply["ok"] is False
    assert reply["error"] == "vsdd review prepare code: story S-9.99 has no worktree to review."
    code, out, err = _vsdd(
        root, "review", "prepare", "diff", "deadbeefdead", "--json"
    )
    assert code == 1
    reply = json.loads(out)
    assert reply["error"]


def test_numbering(tmp_path):
    """The report number is one above the highest ``<date>-<lens>-<n>.md``
    there, 1 for none; another lens or date counts as none. The seeded names
    carry today's date, as the command's own stamp reads it."""
    from vsdd.state.store import now as now_stamp

    root, tree, base, run = _ready(tmp_path)
    date = now_stamp()[:10]
    reviews = root / ".factory" / "reviews"
    import json

    def reset(files):
        if reviews.is_dir():
            for path in reviews.iterdir():
                path.unlink()
        for name in files:
            reviews.mkdir(parents=True, exist_ok=True)
            (reviews / name).write_text("# report\n", encoding="utf-8")

    def ask(lens):
        code, out, err = _vsdd(root, "review", "prepare", lens, "--json")
        assert code == 0, (out, err)
        return json.loads(out)["report"]

    def name_of(report):
        return report.split("/")[-1]

    assert name_of(ask("security")).endswith("-security-1.md")
    # One file with -1 there: the next is 2.
    reset([f"{date}-security-1.md"])
    assert name_of(ask("security")).endswith("-security-2.md")
    # -1 and -3 there: 4.
    reset([f"{date}-security-1.md", f"{date}-security-3.md"])
    assert name_of(ask("security")).endswith("-security-4.md")
    # Another lens there: the security count starts at 1.
    reset([f"{date}-diff-7.md"])
    assert name_of(ask("security")).endswith("-security-1.md")
    # Another date and a stray name are ignored.
    reset(["2020-01-01-security-9.md", "stray.md"])
    assert name_of(ask("security")).endswith("-security-1.md")


def test_prepare_paths(tmp_path):
    """A base the configuration names but the clone does not carry, a target
    that is no commit, and the refused targets of 3.5."""
    from tests.unit import story_ready

    root, tree, base, run = _ready(tmp_path)
    import json

    # No local integration branch: merge-base fails, exit 1 with git's line
    # (not an internal error).
    story_ready.set_keys(root, "branches", integration="vanished-branch")
    code, out, err = _vsdd(root, "review", "prepare", "diff", "--json")
    assert code == 1, (out, err)
    reply = json.loads(out)
    assert reply["error"]
    assert "internal error" not in reply["error"]
    for key in ("lens", "agent", "method", "patch", "base", "head", "report", "error"):
        assert key in reply, key

    # A target that is no commit: exit 1 with git's own words (--verify
    # without --quiet).
    code, out, err = _vsdd(root, "review", "prepare", "diff", "deadbeefdead", "--json")
    assert code == 1, (out, err)
    reply = json.loads(out)
    assert "fatal" in reply["error"], reply

    # Restore the default branch, for the refusal rows.
    story_ready.set_keys(root, "branches", integration="develop")
    code, out, err = _vsdd(root, "review", "prepare", "diff", base, "--json")
    assert code == 0, (out, err)

    # A target beginning '-', refused for either lens.
    code, out, err = _vsdd(root, "review", "prepare", "diff", "--", "-R")
    assert code == 2, (out, err)
    code, out, err = _vsdd(root, "review", "prepare", "code", "--", "-x")
    assert code == 2, (out, err)

    # A story id that is no safe segment.
    code, out, err = _vsdd(root, "review", "prepare", "code", "../x")
    assert code == 2, (out, err)
    assert "internal error" not in err, err

    # An unborn HEAD (a clone put on a fresh branch before its first commit):
    # the head cannot be named — exit 1 with git's own fatal line, every key
    # carried, never an internal error (WR-verdicts-rest-4 (4)).
    _git(root, "checkout", "--orphan", "brand-new")
    code, out, err = _vsdd(root, "review", "prepare", "diff", base, "--json")
    assert code == 1, (out, err)
    reply = json.loads(out)
    assert "fatal" in reply["error"], reply
    assert "internal error" not in reply["error"], reply
    assert "internal error" not in err, err
    for key in ("lens", "agent", "method", "patch", "base", "head", "report", "error"):
        assert key in reply, key


def test_prepare_unicode(tmp_path):
    """The plan's test file named with a space and an accent (plan section 7):
    the story's patch is written and holds the file's diff."""
    root, tree, base, run = _ready(tmp_path)
    (tree / "a é.txt").write_text("accented\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "accented")
    code, out, err = _vsdd(root, "review", "prepare", "code", SUBJECT, "--json")
    assert code == 0, (out, err)
    import json

    reply = json.loads(out)
    patch = Path(reply["patch"])
    assert patch.is_file(), reply
    text = patch.read_text(encoding="utf-8")
    # Git's own quoting of the name, or the raw name.
    assert "a é.txt" in text or "\\303\\251" in text, text
