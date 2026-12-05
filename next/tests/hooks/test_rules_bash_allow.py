"""The extended ``git`` form of auto-allow (plan wave-3 rules-bash 7,
``Ta``): the rows of 3.6, the no-permit side, and a differential over 500
seeded texts against a second checker written from 3.6's sentence.
"""

from __future__ import annotations

import json
import os
from itertools import product

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks.model import RuleEntry

AUTO_ALLOW = RuleEntry(id="auto-allow", on=(("PreToolUse", ("Bash",)),),
                       kind="gate", fail="closed")

AGENT = "vsdd-factory:implementer"
STORY = "S-9.9"


def _project(tmp_path, scope: str):
    """One surveyed story project, at the scope asked (the world of the
    auto-allow rows, plan 7): the worktree the git form approves in is the
    real one the project recorded at its init."""
    project = rule_projects.story_project(tmp_path)
    (project.worktree / "src").mkdir(parents=True, exist_ok=True)
    (project.worktree / "src" / "lib.rs").write_text("fn main() {}\n",
                                                     encoding="utf-8")
    _set_rule_option(project.root, "auto-allow", "scope", f"'{scope}'")
    return {"root": project.root, "wt": project.worktree}


def _set_rule_option(root, rule: str, key: str, value: str) -> None:
    """One rule option set or replaced in the project's configuration, in
    the table the file already declares or a new one (never a doubled
    table)."""
    config = root / ".factory" / "factory.toml"
    lines = config.read_text(encoding="utf-8").splitlines(keepends=True)
    marker = f"[hooks.rules.{rule}]"
    key_line = f"{key} = {value}\n"
    if any(line.strip() == marker for line in lines):
        at = next(index for index, line in enumerate(lines)
                  if line.strip() == marker)
        end = at + 1
        while end < len(lines) and not lines[end].strip().startswith("["):
            end += 1
        body = lines[at + 1:end]
        kept = [line for line in body if not line.startswith(f"{key} =")]
        lines[at + 1:end] = kept + [key_line]
    else:
        if lines and lines[-1].strip():
            lines.append("\n")
        lines.append(f"{marker}\n")
        lines.append(key_line)
    config.write_text("".join(lines), encoding="utf-8")


def _run(root, command: str, agent: str = AGENT):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(root["wt"])
    payload["tool_input"] = {"command": command}
    if agent:
        payload["agent_type"] = agent
    code, out, err = helpers.run_hook(json.dumps(payload), "gate",
                                      entries=[AUTO_ALLOW],
                                      env=base_env(root["root"]))
    return _permitted(out), code, err


def _permitted(out: str) -> bool:
    """Whether the runner printed the rule's permit: the decision reason
    names the rule (the runner's own decision reading)."""
    if not out.strip():
        return False
    parsed = json.loads(out)
    reason = parsed.get("hookSpecificOutput", {}).get(
        "permissionDecisionReason", "")
    return "auto-allow" in reason


def test_rows(tmp_path):
    """Row `extended`: the read forms of 3.6 are approved (plan 7)."""
    root = _project(tmp_path, "extended")
    for command in (
        "git show --stat HEAD",
        "git rev-parse --short HEAD",
        "git rev-list --count --all",
        "git ls-files",
        "git ls-tree --name-only HEAD",
        "git branch -a",
        "git branch --contains HEAD",
        "git branch --points-at HEAD",
        "git tag -n5",
        "git stash list",
        "git worktree list",
        "git -C . status --short",
        "git log --oneline -5",
        "git status --short",
        "git diff --stat",
    ):
        permitted, code, err = _run(root, command)
        assert permitted, (command, code, err)


def test_no_permit(tmp_path):
    """No permit at ``core``; with an option outside the table; with an
    operand that holds ``:``; for ``git branch t``; for the host tool's read
    (plan 7, RB-2, D7). At ``extended`` the same read form approves."""
    root = _project(tmp_path, "core")
    for command in (
        "git show --stat HEAD",
        "git show --output=x HEAD",
        "git show HEAD:src/lib.rs",
        "git branch t",
        "gh pr view 12",
    ):
        permitted, code, err = _run(root, command)
        assert not permitted, (command, err)
    extended = _project(tmp_path / "ext", "extended")
    permitted, _code, _err = _run(extended, "git show --stat HEAD")
    assert permitted


def test_extended_colon_no_permit(tmp_path):
    """D7 at ``extended``: an operand with ``:`` reads another branch's file
    and gets no permit (plan 7)."""
    root = _project(tmp_path, "extended")
    permitted, _code, _err = _run(root, "git show HEAD:src/lib.rs")
    assert not permitted


def test_differential(tmp_path):
    """5.4: a second checker written from 3.6's sentence, against the rule,
    over 500 seeded texts."""
    from vsdd.hooks import gitcmd, shell

    root = _project(tmp_path, "extended")
    subs = ("show", "rev-parse", "rev-list", "ls-files", "ls-tree", "blame",
            "grep", "shortlog", "branch", "tag", "remote", "stash",
            "worktree", "cat-file", "describe", "merge-base", "push",
            "commit", "add")
    options = ("--sort=x", "--format=%h", "--stat", "--name-only",
               "--oneline", "--short", "--verify", "--count", "--all",
               "--exclude-standard", "-z", "-r", "-n 5", "-L 1,2", "-e x",
               "-s", "--bogus")
    operands = ("HEAD", "HEAD:src/lib.rs", ".", "t", "--", "")
    # the seeds reach every verb with options (the finding WR-rules-bash-10):
    # each verb gets its bare and HEAD forms, then the option cross product
    # until the verb's share of the 500 is met
    share = 500 // len(subs)
    seeds = []
    for sub in subs:
        own = [f"git {sub}", f"git {sub} HEAD"]
        for sub_, option, operand in product((sub,), options, operands):
            own.append(f"git {sub_} {option} {operand}".strip())
        seeds.extend(own[:share])
    # the verbs share the 500 evenly; the remainder tops the list up
    seen = set(seeds)
    for sub in subs:
        for option in options:
            candidate = f"git {sub} {option} HEAD"
            if len(seeds) >= 500:
                break
            if candidate not in seen:
                seen.add(candidate)
                seeds.append(candidate)
    assert len(seeds) == 500
    assert any("branch --sort=x" in seed for seed in seeds)
    assert any("tag --sort=x" in seed for seed in seeds)

    def second_checker(text: str) -> bool:
        """3.6's sentence, spelled independently of the rule's code."""
        command = shell.parse(text, str(root["wt"]))
        if command.opaque or len(command.segments) != 1:
            return False
        segment = command.segments[0]
        if os.path.basename(segment.program) != "git":
            return False
        call = gitcmd.read(segment)
        if call is None or call.why not in ("", "options"):
            return False
        if call.verb not in GIT_READ_VERBS:
            return False
        # the words rule of 3.6, read here from the sentence's option rows:
        # every option word is one the row accepts, an option's value taken
        # whole, every operand free of a colon
        flags = _FLAGS.get(call.verb, ())
        prefixes = _PREFIXES.get(call.verb, ())
        rest = list(call.rest)
        for index, word in enumerate(rest):
            if word in _VALUED_PER_VERB.get(call.verb, ()):
                rest[index] = None
                if index + 1 < len(rest):
                    rest[index + 1] = None
        past_options = False
        for word in rest:
            if word is None:
                continue
            if word == "--":
                past_options = True
                continue
            if past_options or not word.startswith("-") or word == "-":
                continue  # an operand: the colon rule judged it above
            if word.startswith("--"):
                name = word.split("=", 1)[0]
                if name in flags:
                    continue
                if any(word.startswith(prefix) for prefix in prefixes):
                    continue
                return False
            if not all(letter in _CLUSTERS.get(call.verb, "")
                       for letter in word[1:]):
                return False
        for word in call.operands:
            if ":" in word:
                return False
        # the listing forms: the operand rules of the family table's
        # sentences (an operand only with -l or --list for branch and tag;
        # the first operand show or get-url, list, show)
        if call.verb in ("branch", "tag"):
            if call.operands and not any(word in ("-l", "--list")
                                         for word in call.rest):
                return False
        if call.verb == "remote" and call.operands \
                and call.operands[0] not in ("show", "get-url"):
            return False
        if call.verb == "stash" and (not call.operands
                                     or call.operands[0] not in ("list", "show")):
            return False
        if call.verb == "worktree" and (not call.operands
                                        or call.operands[0] != "list"):
            return False
        return True

    disagreements = []
    for text in seeds:
        permitted, _code, _err = _run(root, text)
        want = second_checker(text)
        if permitted != want:
            disagreements.append((text, permitted, want))
    assert not disagreements, disagreements[:8]


#: The read verbs of 3.6, as the sentence names them.
GIT_READ_VERBS = frozenset({
    "show", "rev-parse", "rev-list", "ls-files", "ls-tree", "blame", "grep",
    "shortlog", "branch", "tag", "remote", "stash", "worktree", "cat-file",
    "describe", "merge-base",
})

#: The option rows of 3.6, for the differential's second checker: the
#: clusters of single-dash letters, the valued options, and the flags of
#: each verb.
_CLUSTERS = {
    "show": "s", "rev-parse": "", "rev-list": "", "ls-files": "mosdc",
    "ls-tree": "rtl", "blame": "wsfn", "grep": "nilLcwEFI", "shortlog": "sne",
    "branch": "arlv", "tag": "arlv", "remote": "", "stash": "", "worktree": "",
    "cat-file": "", "describe": "", "merge-base": "",
}
_VALUED_PER_VERB = {"rev-list": {"-n"}, "blame": {"-L"}, "grep": {"-e"}}
_FLAGS = {
    "show": {"--stat", "--name-only", "--oneline"},
    "rev-parse": {"--short", "--abbrev-ref", "--verify"},
    "rev-list": {"--count", "--all", "--first-parent"},
    "ls-files": {"--exclude-standard"},
    "ls-tree": {"--name-only"},
    "blame": set(), "grep": set(), "shortlog": set(),
    "branch": {"-a", "--all", "-r", "--remotes", "-l", "--list", "-v", "-vv",
                "--verbose", "--show-current", "--merged", "--no-merged",
                "--contains", "--no-contains"},
    "tag": {"-a", "--all", "-r", "--remotes", "-l", "--list", "-v", "-vv",
            "--verbose"},
    "remote": set(), "stash": set(), "worktree": set(), "cat-file": set(),
    "describe": set(), "merge-base": set(),
}
_PREFIXES = {
    "branch": ("--sort=", "--format="),
    "tag": ("--sort=", "--format="),
}
