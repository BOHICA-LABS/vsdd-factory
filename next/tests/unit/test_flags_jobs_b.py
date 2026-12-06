"""F-RUNBOOK, the row `runbook` of the release baseline (plan 3.3, D10;
tests b::*). Each refusing case first shows the same tree accepted. The
finding's clause is `F-RUNBOOK.<code>:<path>`, the category `docs`, the
owner `technical-writer` (3.3, WR-flags-jobs-4)."""

from tests.unit import flags_jobs_project as F
from vsdd.flags import tree_checks as TC

# the unit's one fixture module, registered as a plugin, never imported by hand
# (WR-flags-jobs-15)
pytest_plugins = ["tests.unit.flags_jobs_project"]

RUNBOOK = """# The runbook

## Kill switch

Turn the flag off in the admin panel.

## Verify a rollback

Open the landing page and read the banner.
"""


def _with_runbook(tmp_path, body=RUNBOOK, *, name="docs/runbook.md", gate="release"):
    files = {name: body} if body is not None else {}
    t = F.tree(tmp_path, files=files, gate=gate,
               extra_flags={"runbook": name})
    if body is None:
        # the sample plants the runbook by default: gone means gone
        (t.root / name).unlink()
    return t

def _judge(t):
    """The row `runbook` of the release baseline, judged: the release
    `flags` row runs F-RUNBOOK never (WR-flags-jobs-4)."""
    return TC.RUNBOOK.judge(t.scope, [])


def _runbook_findings(outcome):
    return [f for f in outcome.findings
            if f["spec_ref"].startswith("F-RUNBOOK.")]


def test_clauses(tmp_path, pc_standin):
    """b::clauses — missing; both headings with text: held; one without:
    refused, with the clause `F-RUNBOOK.kill-switch:<path>`, the category
    `docs` and the owner `technical-writer`; the remedy of M2 written, then
    held."""
    t = _with_runbook(tmp_path)
    outcome = _judge(t)
    assert not [f for f in outcome.failures if "F-RUNBOOK" in f], outcome.failures
    # one heading without text under it
    t2 = _with_runbook(tmp_path / "half", body="""# The runbook

## Kill switch

Turn the flag off in the admin panel.

## Verify a rollback
""")
    outcome = _judge(t2)
    made = [f for f in outcome.findings
            if f["spec_ref"] == "F-RUNBOOK.verify-rollback:docs/runbook.md"]
    assert made, outcome.failures
    assert made[0]["owner"] == "technical-writer"
    assert made[0]["severity"] == "high"
    assert made[0]["category"] == "docs"
    # a missing runbook is the `missing` refusal, not a cannot-measure
    t3 = _with_runbook(tmp_path / "gone", body=None)
    outcome = _judge(t3)
    made = [f for f in outcome.findings
            if f["spec_ref"] == "F-RUNBOOK.missing:docs/runbook.md"]
    assert made, outcome.failures
    assert made[0]["owner"] == "technical-writer"
    assert made[0]["category"] == "docs"
    assert "docs/runbook.md is missing" in made[0]["observed"]
    # the failure line of the release runbook row names the count
    assert any(f.startswith("flags: F-RUNBOOK:") for f in outcome.failures), \
        outcome.failures
    # the remedy, M2: the heading gains its text
    t2.commit({"docs/runbook.md": RUNBOOK})
    outcome = _judge(t2)
    assert not [f for f in outcome.failures if "F-RUNBOOK" in f], outcome.failures


def test_examples(tmp_path, pc_standin):
    """b::examples — the grammar of D10 by hand: text under a sub-heading
    only: held; fenced: refused; lower case: held; `## Kill switch
    procedure`: held; the heading last."""
    def held(body):
        t = _runbook(tmp_path / f"h{abs(hash(body)) % 10 ** 8}", body)
        outcome = _judge(t)
        return not [f for f in outcome.failures if "F-RUNBOOK" in f]

    def refused(body):
        t = _runbook(tmp_path / f"r{abs(hash(body)) % 10 ** 8}", body)
        outcome = _judge(t)
        return [f for f in outcome.failures if "F-RUNBOOK" in f]
    # text under a sub-heading of the heading: held
    assert held("""# Runbook

## Kill switch

### How

Turn it off.

## Verify a rollback

Read the banner.
""")
    # the heading text inside a code fence is no heading: refused
    assert refused("""# Runbook

```
## Kill switch
```

## Verify a rollback

Read the banner.
""")
    # lower case: held (the comparison ignores case)
    assert held("""# Runbook

## kill switch

Turn it off.

## verify a rollback

Read the banner.
""")
    # `## Kill switch procedure`: held (contains)
    assert held("""# Runbook

## Kill switch procedure

Turn it off.

## Verify a rollback

Read the banner.
""")
    # the heading last, no text under: refused
    assert refused("""# Runbook

## Verify a rollback

Read the banner.

## Kill switch
""")


def _runbook(tmp_path, body, *, gate="release"):
    return F.tree(tmp_path, files={"docs/runbook.md": body}, gate=gate,
                  extra_flags={"runbook": "docs/runbook.md"})


def test_paths(tmp_path, pc_standin):
    """b::paths — the runbook path absolute, with `..`, or a directory, and
    a runbook that is a link — inside the tree or outside it (5.1's sixth
    row, WR-flags-jobs-5): the `missing` refusal, never a pass."""
    import os

    for bad in ("/etc/passwd", "../outside.md", "docs"):
        t = F.tree(tmp_path / bad.replace("/", "_").replace(".", ""),
                   gate="release", extra_flags={"runbook": bad})
        outcome = _judge(t)
        made = _runbook_findings(outcome)
        assert any("missing" in f["spec_ref"] for f in made), (bad, outcome.failures)
    # a link to a file inside the tree: refused as missing
    t = _with_runbook(tmp_path / "link-in")
    os.symlink("runbook.md", t.root / "docs" / "linked.md")
    _retarget(t, "docs/linked.md")
    outcome = _judge(t)
    assert any("missing" in f["spec_ref"] for f in _runbook_findings(outcome)), \
        outcome.failures
    # a link to a file outside the tree: refused as missing
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "real.md").write_text(RUNBOOK, encoding="utf-8")
    t = _with_runbook(tmp_path / "link-out")
    os.symlink(outside / "real.md", t.root / "docs" / "away.md")
    _retarget(t, "docs/away.md")
    outcome = _judge(t)
    assert any("missing" in f["spec_ref"] for f in _runbook_findings(outcome)), \
        outcome.failures


def _retarget(t, name: str) -> None:
    from tests.unit._repo import set_keys

    set_keys(t.root, "flags", runbook=name)
    t.reload()


def _regex_headed(body: str, phrase: str) -> bool:
    """The second reader of D10 (5.4.1): the headings found by a regular
    expression over the unfenced lines, the text under them by slicing.
    A fence is read by the rule of both markers, written here on its own
    and importing nothing from the walker (WB-catalogue-1): three or more
    backticks or tildes open it, a run of the same marker at least as long
    closes it, and a line of the other marker or a shorter run is the
    fence's content. A line that begins with three backticks is neither a
    heading nor text; a line inside a fence is text under the heading, as
    `headed` reads it; a tilde delimiter is still read as text, as `headed`
    reads it on this tree (co-final-product-55-C1-3 names it: when `headed`
    takes the walker's delimiters, this reader follows). The heading rule is
    the count of the leading `#`, with no space required: the rule
    `state.artifacts._headings` and the module's one walker walk."""
    import re

    lines = body.splitlines()
    inside: set[int] = set()  # the lines a fence holds, its delimiters apart
    opener = ""
    for at, one in enumerate(lines):
        run = re.match(r"`{3,}|~{3,}", one.strip())
        if not opener:
            if run:
                opener = run.group(0)
        elif run and run.group(0)[0] == opener[0] and len(run.group(0)) >= len(opener):
            opener = ""
        else:
            inside.add(at)

    def fenced(index: int) -> bool:
        return index in inside

    headings = []
    for index, line in enumerate(lines):
        if fenced(index):
            continue
        match = re.match(r"^\s*(#+)(.+?)\s*$", line)
        if match:
            headings.append((index, len(match.group(1)), match.group(2).strip()))
    wanted = phrase.casefold()
    for position, (lineno, level, text) in enumerate(headings):
        if wanted not in text.casefold():
            continue
        stop = len(lines)
        for later, later_level, _text in headings[position + 1:]:
            if later_level <= level:
                stop = later
                break
        for offset, line in enumerate(lines[lineno + 1:stop], start=lineno + 1):
            stripped = line.strip()
            if not stripped or stripped.startswith("```"):
                continue  # blank, or the delimiter itself: no text under
            if not fenced(offset) and re.match(r"^\s*#+.+$", stripped):
                continue  # a real heading with text: no text under
            return True
    return False


def test_differential(tmp_path, pc_standin):
    """b::differential — a second reader of D10 by regular expression over
    300 generated bodies; `headed` agrees with it, fence copy traps
    included (WR-flags-jobs-6); and the heading lines the module walks —
    the one walker `headed` reads — project to the pairs
    `state.artifacts._headings` walks, so `headed` is no second rule beside
    it (WR-flags-jobs-C1-2, until flags-plan's public walker stands). The
    generator emits `~~~` lines and headings with no space after the hashes,
    so a fence rule that takes a tilde fence for prose again (WB-catalogue-1:
    the walker reads both markers) or a space requirement is visible."""
    import random

    from vsdd.state import artifacts

    rnd = random.Random(20261202)
    words = ("Kill switch", "kill switch", "KILL SWITCH", "Kill Switch Procedure",
             "Verify a rollback", "verify A Rollback", "The other heading")
    for case in range(300):
        lines = []
        for _step in range(rnd.randint(2, 16)):
            pick = rnd.random()
            if pick < 0.12:
                lines.append("```")
            elif pick < 0.18:
                lines.append("~~~")
            elif pick < 0.48:
                level = rnd.randint(1, 4)
                space = " " if rnd.random() < 0.7 else ""
                lines.append("#" * level + space + rnd.choice(words))
            elif pick < 0.58:
                lines.append("")
            else:
                lines.append(rnd.choice(["Turn it off.", "  # remark",
                                         "text here", "Read the banner."]))
        body = "\n".join(lines) + "\n"
        want = TC.headed(body, "kill switch")
        assert want == _regex_headed(body, "kill switch"), (case, body)
        assert [(one[1], one[2]) for one in artifacts.heading_lines(body)] \
            == artifacts.headings(body), (case, body)


def test_headings_real():
    """Through the real public walker (ORCH-259): the line indices
    `artifacts.heading_lines` answers are the heading lines `headed`
    judges, so `headed` reads the walker instead of keeping a rule of its
    own, and `artifacts.headings` is the walker's ``(level, text)``
    projection."""
    from vsdd.state import artifacts

    body = "# Runbook\n\n## Kill switch\n\nTurn it off.\n"
    heads = artifacts.heading_lines(body)
    lines = body.splitlines()
    texts = [lines[index] for index, _level, _text in heads]
    assert any("Kill switch" in one for one in texts)
    assert [(level, text) for _index, level, text in heads] \
        == artifacts.headings(body)
    assert TC.headed(body, "kill switch") is True
