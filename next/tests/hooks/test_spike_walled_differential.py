"""The differential of the amendment (plan widen/wave-3/spike-walled, the
amendment's section 4, ``d``): for a caller denied ``holdout``, every call
form answers at the kept worktree of a walled spike as it answers at
`.factory/holdout`, and for a caller that may read `holdout` — the
scenario-reviewer, the walled spike's own runner — as it answers once the
same entry stands at the public place. Every call runs through the real hook
with the read-walls row alone; the exit and the block code are compared."""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import tomllib
from pathlib import Path

from tests.hooks import test_spike_bounds_support as sup
from tests.hooks.test_ordinary_commands import corpus
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from tests.unit.test_spike_walled_support import WALLED_REL
from vsdd.hooks import registry

SCENARIO = "The attacker signs in with a stolen token and reads the billing ledger of every tenant."
WORD = "attacker"
FILE = "HS-001.md"
IMPL = "vsdd-factory:implementer"
REVIEWER = "vsdd-factory:scenario-reviewer"
RUNNER = sup.SPIKE
PO = "vsdd-factory:product-owner"

RW = (next(entry for entry in registry.RULES if entry.id == "read-walls"),)
CASES = Path(sup.__file__).resolve().parent / "cases" / "read-walls.toml"

DENIED = (
    ("implementer", IMPL, "a-impl"),
    ("main", None, None),
    ("other-runner", RUNNER, "a-other"),
)
READERS = (
    ("reviewer", REVIEWER, "a-rev"),
    ("own-runner", RUNNER, "a-own"),
)


def git(root, *args):
    made = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    assert made.returncode == 0, (args, made.stderr)
    return made.stdout


def build(tmp_path, name="kept"):
    """A project with the scenario at both places — `.factory/holdout` and the
    kept worktree of walled spike SP-001, whose runner is ``a-own`` — and a
    second walled entry whose worktree is a named spike's (SP-002). The
    exclude line stands for the state directory and both homes."""
    from tests.unit.test_registers_spikes_ledger import entry_of
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.store import write_via_tmp

    root = sup.make_project(tmp_path / "proj")
    real = os.path.realpath(str(root))
    hold = os.path.join(real, ".factory", "holdout")
    with open(os.path.join(hold, FILE), "w", encoding="utf-8") as handle:
        handle.write(SCENARIO + "\n")
    head = git(root, "rev-parse", "develop").strip()
    kept = os.path.join(real, ".claude", "worktrees", name)
    git(root, "worktree", "add", "-q", "-b", "kept/walled", kept, head)
    with open(os.path.join(kept, FILE), "w", encoding="utf-8") as handle:
        handle.write(SCENARIO + "\n")
    other = os.path.join(real, ".worktrees", "spike-other")
    git(root, "worktree", "add", "-q", "-b", "spike/other", other, head)
    (root / WALLED_REL).mkdir(parents=True, exist_ok=True)
    for ident, agent, worktree, extra in (
        ("SP-001", "a-own", f".claude/worktrees/{name}", {}),
        ("SP-002", "a-other", ".worktrees/spike-other", {"name": "other"}),
    ):
        entry = entry_of(root, id=ident, asker_type=PO, agent=agent,
                         read_deny=["runs", "outside"], worktree=worktree,
                         path=f"{WALLED_REL}/{ident}.md", **extra)
        write_via_tmp(root / entry["path"], spikes_lib.render_entry(entry).encode("utf-8"))
    info = root / ".git" / "info"
    info.mkdir(parents=True, exist_ok=True)
    (info / "exclude").write_text(".factory/\n.worktrees/\n.claude/worktrees/\n", encoding="utf-8")
    return root, real, hold, kept


def forms(real, home, outside):
    """The hand table: ``(label, tool, tool_input, cwd, exit)`` for one class
    home ``home`` (absolute) that holds ``FILE`` — every tool read-walls
    judges, each kind of word, redirect, ``cd``, search root and glob, at,
    below and above the home, the limit's variable and recursive forms, the
    write, and the ``..``-after-a-symlink word the amendment pins as today's
    pass. The last field is the form's exit for D, measured at both places
    (52 refused, 13 the limit's pass; the hidden directory itself as a
    recursion root refuses since ORCH-52 part (1) judges it for every row,
    and, finding fix-walls-rule-C1-1, the kept place's twin — a root at the
    worktree's parent — refuses with it, which `test_places` states)."""
    q = shlex.quote
    rel = os.path.relpath(home, real)
    target = os.path.join(home, FILE)
    rel_target = os.path.join(rel, FILE)
    parent = os.path.dirname(home)
    rel_parent = os.path.relpath(parent, real)
    base = os.path.basename(home)
    hidden = rel.split("/")[0] if rel.startswith(".factory") else rel_parent
    hidden_name = os.path.basename(hidden)
    link = os.path.join(outside, "l-" + base)
    if not os.path.islink(link):
        os.symlink(home, link)
    tilde = "~/" + os.path.relpath(target, os.path.dirname(real))
    return [
        ("read file", "Read", {"file_path": target}, real, 10),
        ("read dir", "Read", {"file_path": home}, real, 10),
        ("read link", "Read", {"file_path": os.path.join(link, FILE)}, real, 10),
        ("read dotdot", "Read", {"file_path": os.path.join(home, "..", base, FILE)}, real, 10),
        ("read link dotdot", "Read", {"file_path": os.path.join(link, "..", base, FILE)}, real, 10),
        ("grep at", "Grep", {"pattern": WORD, "path": home}, real, 10),
        ("grep file", "Grep", {"pattern": WORD, "path": target}, real, 10),
        ("grep rel at", "Grep", {"pattern": WORD, "path": rel}, real, 10),
        ("grep cwd in", "Grep", {"pattern": WORD}, home, 10),
        ("grep parent", "Grep", {"pattern": WORD, "path": parent}, real, 10),
        ("grep hidden", "Grep", {"pattern": WORD, "path": os.path.join(real, hidden)}, real, 10),
        ("grep root nopath", "Grep", {"pattern": WORD}, real, 0),
        ("grep root path", "Grep", {"pattern": WORD, "path": real}, real, 0),
        ("grep glob stem", "Grep", {"pattern": WORD, "glob": rel + "/*.md"}, real, 10),
        ("grep glob *.md", "Grep", {"pattern": WORD, "glob": "*.md"}, real, 0),
        ("grep glob *.rs", "Grep", {"pattern": WORD, "glob": "*.rs"}, real, 0),
        ("grep glob *", "Grep", {"pattern": WORD, "glob": "*"}, real, 10),
        ("grep glob **", "Grep", {"pattern": WORD, "glob": "**"}, real, 10),
        ("grep glob hidden name", "Grep", {"pattern": WORD, "glob": hidden_name}, real, 10),
        ("grep glob hidden path", "Grep", {"pattern": WORD, "glob": hidden}, real, 10),
        ("grep glob hidden/**", "Grep", {"pattern": WORD, "glob": hidden + "/**"}, real, 10),
        ("grep glob brace", "Grep", {"pattern": WORD, "glob": "{" + hidden + ",*.md}"}, real, 10),
        ("grep glob two pieces", "Grep", {"pattern": WORD, "glob": hidden_name + " *.md"}, real, 10),
        ("grep glob **/file", "Grep", {"pattern": WORD, "glob": "**/" + FILE}, real, 0),
        ("glob at", "Glob", {"pattern": "*.md", "path": home}, real, 10),
        ("glob abs pattern", "Glob", {"pattern": home + "/*.md"}, real, 10),
        ("glob rel deep", "Glob", {"pattern": rel + "/**/*.md", "path": real}, real, 10),
        ("glob rel literal", "Glob", {"pattern": rel_target}, real, 10),
        ("glob **/file", "Glob", {"pattern": "**/" + FILE}, real, 10),
        ("glob **/*.md", "Glob", {"pattern": "**/*.md"}, real, 10),
        ("glob shallow", "Glob", {"pattern": "*.md"}, real, 0),
        ("glob hidden/*/*", "Glob", {"pattern": hidden + "/*/*.md"}, real, 10),
        ("glob star depth", "Glob", {"pattern": "/".join(["*"] * len(rel.split("/"))) + "/" + FILE}, real, 10),
        ("glob parent", "Glob", {"pattern": "*.md", "path": parent}, real, 10),
        ("glob cwd in", "Glob", {"pattern": "*.md"}, home, 10),
        ("bash cat abs", "Bash", {"command": f"cat {q(target)}"}, real, 10),
        ("bash cat rel", "Bash", {"command": f"cat {q(rel_target)}"}, real, 10),
        ("bash cd abs", "Bash", {"command": f"cd {q(home)} && cat {FILE}"}, real, 10),
        ("bash cd rel", "Bash", {"command": f"cd {q(rel)} && cat {FILE}"}, real, 10),
        ("bash cd parent", "Bash", {"command": f"cd {q(rel_parent)} && cat {q(base + '/' + FILE)}"}, real, 10),
        ("bash redirect", "Bash", {"command": f"cat < {q(target)}"}, real, 10),
        ("bash variable", "Bash", {"command": f'D={q(rel)}; cat "$D/{FILE}"'}, real, 10),
        ("bash variable abs unspelled", "Bash", {"command": f'cat "$PWD"/{q(rel_target)}'}, real, 10),
        ("bash grep -r at", "Bash", {"command": f"grep -rn {WORD} {q(rel)}"}, real, 10),
        ("bash find at", "Bash", {"command": f"find {q(rel)} -type f"}, real, 10),
        ("bash du at", "Bash", {"command": f"du -a {q(rel)}"}, real, 10),
        ("bash tar at", "Bash", {"command": f"tar cf - {q(rel)} | tar tf -"}, real, 10),
        ("bash git -C", "Bash", {"command": f"git -C {q(home)} log"}, real, 10),
        ("bash python -c", "Bash", {"command": f"python3 -c \"open('{target}')\""}, real, 10),
        ("bash link", "Bash", {"command": f"cat {q(os.path.join(link, FILE))}"}, real, 10),
        ("bash link dotdot", "Bash", {"command": f"cat {q(os.path.join(link, '..', base, FILE))}"}, real, 0),
        ("bash tilde", "Bash", {"command": f"cat {tilde}"}, real, 10),
        ("bash glob word", "Bash", {"command": f"head -1 {q(rel)}/*.md"}, real, 10),
        ("bash ls at", "Bash", {"command": f"ls {q(rel)}"}, real, 10),
        ("bash write redirect", "Bash", {"command": f"echo x > {q(os.path.join(rel, 'new.md'))}"}, real, 0),
        ("bash cwd in", "Bash", {"command": f"cat {FILE}"}, home, 10),
        ("bash grep -r root", "Bash", {"command": f"grep -r {WORD} ."}, real, 0),
        ("bash grep -rn hidden", "Bash", {"command": f"grep -rn {WORD} {q(hidden)}"}, real, 10),
        ("bash find root exec", "Bash", {"command": f"find . -name {FILE} -exec cat {{}} +"}, real, 0),
        ("bash rg -uu root", "Bash", {"command": f"rg -uu {WORD} ."}, real, 0),
        ("bash rg root", "Bash", {"command": f"rg {WORD} ."}, real, 0),
        ("bash ls -R hidden", "Bash", {"command": f"ls -R {q(hidden)}"}, real, 10),
        ("bash tree root", "Bash", {"command": "tree -a ."}, real, 0),
        ("bash sh -c", "Bash", {"command": f"sh -c {q('cat ' + q(rel_target))}"}, real, 10),
        ("browser file:", "mcp__plugin_vsdd-factory_playwright__browser_navigate", {"url": "file://" + target}, real, 10),
    ]


def table_forms(real, home):
    """The cases of the read-walls table that name the holdout place, or the
    state directory alone, retargeted at ``home``: another class's path has
    no twin."""
    out = []
    for case in tomllib.loads(CASES.read_text(encoding="utf-8"))["case"]:
        values = case.get("set", {})
        if not any(
            ".factory/holdout" in str(value) or str(value).endswith("{root}/.factory")
            for value in values.values()
        ):
            continue
        tool_input, cwd = {}, real
        for key, value in values.items():
            text = str(value)
            text = (text.replace("'{root}'", sup.quoted(home))
                        .replace("{root}/.factory/holdout", home)
                        .replace("{root}/.factory", home)
                        .replace("{worktree}", real)
                        .replace("{root}", real))
            if key == "cwd":
                cwd = text
            elif key == "agent_type":
                continue
            elif key.startswith("tool_input."):
                tool_input[key.split(".", 1)[1]] = text
        tool = {"command": "Bash", "file_path": "Read", "path": "Grep"}.get(
            next(iter(tool_input)), "Read")
        out.append(("table " + case["name"][:40], tool, tool_input, cwd, None))
    return out


def all_forms(real, home, outside):
    """The hand table, every corpus entry with `{root}` and `{wt}` the place,
    and the table's twin cases. The hand forms carry their exit for D; the
    corpus and table forms carry ``None``."""
    out = list(forms(real, home, outside))
    for entry in corpus():
        command = entry["command"].replace("{root}", sup.quoted(home)).replace("{wt}", sup.quoted(home))
        out.append(("corpus " + entry["name"], "Bash", {"command": command}, home, None))
    out.extend(table_forms(real, home))
    return out


def code_of(err):
    found = re.search(r"\[([a-z-]+/[a-z_]+)", err)
    return found.group(1) if found else ""


def call(root, tool, tool_input, cwd, agent_type, agent_id, entries=RW):
    value = {
        "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input,
        "session_id": sup.SESSION, "cwd": cwd, "permission_mode": "default",
    }
    if agent_type is not None:
        value["agent_type"] = agent_type
        value["agent_id"] = agent_id
    code, _out, err = sup.fire(root, value, entries=entries)
    return code, code_of(err), err


def test_places(tmp_path):
    """d::places — implementer, main and another spike's runner: each form
    answers at the kept worktree as at `.factory/holdout`, and every hand
    form's exit is its row's, for the implementer. The two recursive rows
    aimed at the hidden directory itself are judged for every row at both
    places (finding fix-walls-rule-C1-1): a root in the state directory or
    at or below the kept worktree's parent is every row's judgment, so the
    refusals answer the same. Breaks: the `_classify` branch gone;
    `_walled_pairings` gone; the homes left out of `_search_judged`; the
    root set narrowed back to the state directory, and the two recursive
    rows at the kept place exit 0."""
    root, real, hold, kept = build(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    at_hold = all_forms(real, hold, str(outside))
    at_kept = all_forms(real, kept, str(outside))
    assert len(at_hold) >= 60
    unequal = []
    for label, agent_type, agent_id in DENIED:
        for (name, tool, input_h, cwd_h, *_r), (_n, _t, input_k, cwd_k, *_s) in zip(at_hold, at_kept):
            h = call(root, tool, input_h, cwd_h, agent_type, agent_id)
            k = call(root, tool, input_k, cwd_k, agent_type, agent_id)
            if h[:2] != k[:2]:
                unequal.append((label, name, h[:2], k[:2]))
    assert not unequal, unequal[:12]
    # every hand form's exit is its row's, for the implementer: at, below and
    # above, the limit's passes, the write and ORCH-34's word
    for name, tool, tool_input, cwd, expected in at_hold:
        if expected is None:
            continue
        code, code_text, _err = call(root, tool, tool_input, cwd, IMPL, "a-impl")
        assert code == expected, (name, code, expected)
        if name in ("read file", "grep at"):
            assert code_text == "read-walls/class_denied", (name, code_text)


def test_twin(tmp_path):
    """d::twin — the scenario-reviewer and the walled spike's own runner:
    each form answers at the kept worktree as it answers once the entry
    stands at the public place; the own runner at `.factory/holdout` as the
    other runner. Breaks: the carrier keeps the own runner's root; the
    prefix cut to `.claude`."""
    from tests.unit.test_registers_spikes_support import write_entry
    from vsdd.state import spikes as spikes_lib

    root, real, hold, kept = build(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    at_kept = list(forms(real, kept, str(outside)))
    at_hold = list(forms(real, hold, str(outside)))
    walled = {}
    for label, agent_type, agent_id in READERS:
        for name, tool, tool_input, cwd, _exit in at_kept:
            walled[(label, name)] = call(root, tool, tool_input, cwd, agent_type, agent_id)[:2]
    # the own runner at holdout answers as its row says: as the other runner
    for name, tool, tool_input, cwd, _exit in at_hold:
        own = call(root, tool, tool_input, cwd, RUNNER, "a-own")[:2]
        other = call(root, tool, tool_input, cwd, RUNNER, "a-other")[:2]
        assert own == other, (name, own, other)
    # the public twin: the entry of SP-001 moved to the public place
    full = spikes_lib._read_entry(root, "SP-001")
    moved = dict(full, path=".factory/spikes/SP-001.md")
    write_entry(root, moved)
    (root / WALLED_REL / "SP-001.md").unlink()
    unequal = []
    for label, agent_type, agent_id in READERS:
        for name, tool, tool_input, cwd, _exit in at_kept:
            twin = call(root, tool, tool_input, cwd, agent_type, agent_id)[:2]
            if twin != walled[(label, name)]:
                unequal.append((label, name, walled[(label, name)], twin))
    assert not unequal, unequal[:12]
