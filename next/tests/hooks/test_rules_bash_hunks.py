"""The hunks the unit applies (plan wave-3 rules-bash 7, ``Th``): the host
table through merge-guard, the one spelling of the tool, ``shell.walk`` at
its depths, and the secrets rule's reading of a credential call behind a
global option.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.delivery import host
from vsdd.hooks import shell
from vsdd.hooks.model import RuleEntry

MERGE_GUARD = RuleEntry(id="merge-guard", on=(("PreToolUse", ("Bash",)),),
                        kind="gate", fail="closed")
SECRETS = RuleEntry(id="secrets", on=(("PreToolUse", ("Bash",)),),
                    kind="gate", fail="closed")


def _project(tmp_path: Path) -> Path:
    root = tmp_path / "hunk-project"
    root.mkdir()
    (root / ".factory").mkdir()
    (root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    (root / "src").mkdir()
    (root / "src" / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")
    (root / ".env").write_text("VSDD_TEST_API_KEY=vsdd-live-value-42\n",
                               encoding="utf-8")
    import subprocess

    subprocess.run(["git", "init", "-q"], cwd=str(root), check=True,
                   capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@t"], cwd=str(root),
                   check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=str(root),
                   check=True, capture_output=True)
    subprocess.run(["git", "checkout", "-q", "-b", "develop"], cwd=str(root),
                   check=True, capture_output=True)
    return root


def _run(root: Path, command: str, rows, agent: str | None = None):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(root)
    payload["tool_input"]["command"] = command
    if agent:
        payload["agent_type"] = agent
    code, out, err = helpers.run_hook(json.dumps(payload), "gate", entries=rows,
                                      env=base_env(root))
    return code, err


def test_merge_argv(tmp_path, monkeypatch):
    """The host tool's merge is refused by the rule through the host table;
    with the table's row emptied, the same call passes (plan 7)."""
    root = _project(tmp_path)
    code, err = _run(root, "gh pr merge 12 --squash", [MERGE_GUARD],
                     "vsdd-factory:implementer")
    assert code == 10, err
    assert "direct_merge" in err, err
    monkeypatch.setattr(host, "MERGE_ARGV", ())
    code, err = _run(root, "gh pr merge 12 --squash", [MERGE_GUARD],
                     "vsdd-factory:implementer")
    assert code == 0, err


def test_tool_named_once():
    """No file but the host module and the secrets rule spells the tool
    (the finding D33-18): the rules read the tables of the host module."""
    spelled = re.compile(r"[\"']gh[\"']")
    plugin_py = helpers.PLUGIN / "py" / "vsdd"
    offenders = []
    for path in plugin_py.rglob("*.py"):
        if path.name in ("host.py",):
            continue
        if path.name == "secrets.py" and path.parent.name == "rules":
            continue
        if spelled.search(path.read_text(encoding="utf-8")):
            offenders.append(str(path))
    assert not offenders, offenders


def test_walk():
    """``shell.walk`` at depth 0 to 3 (plan 3.4): each segment, then what it
    runs inside itself, depth first and in order — never raising. The order
    beneath depth 1 is asserted (the finding WR-rules-bash-10), and the
    third level is walked, not stopped at two."""
    text = "a; b $(c | d); sh -c 'e; f $(g)'"
    command = shell.parse(text, "/tmp")
    walked = list(shell.walk(command.segments))
    programs = [segment.program for segment in walked]
    assert programs == ["a", "b", "c", "d", "sh", "g", "e", "f", "g"], programs
    deep = shell.parse("a $(b $(c $(d)))", "/tmp")
    deep_programs = [segment.program
                     for segment in shell.walk(deep.segments)]
    assert deep_programs == ["a", "b", "c", "d"], deep_programs
    depth_zero = command.segments
    assert all(segment in walked for segment in depth_zero)
    assert list(shell.walk(())) == []
    assert list(shell.walk((command.segments[0],))) == [command.segments[0]]


def test_secrets(tmp_path):
    """A credential call is refused, behind a global option too; a program
    named for the credential store's neighbour passes (the plan's hunks)."""
    root = _project(tmp_path)
    code, err = _run(root, "git credential fill", [SECRETS])
    assert code == 10 and "credential_print" in err, err
    code, err = _run(root, "git -c credential.helper= credential fill", [SECRETS])
    assert code == 10 and "credential_print" in err, err
    code, err = _run(root, "git credential-osxkeychain get", [SECRETS])
    assert code == 10 and "credential_print" in err, err
    code, err = _run(root, "git-credential-osxkeychain get", [SECRETS])
    assert code == 10 and "credential_print" in err, err
    code, err = _run(root, "git-cred get", [SECRETS])
    assert code == 0, err


def test_config_subcommand_form_reads_options_where_they_stand(tmp_path):
    """After a subcommand word git's own reading holds (the finding
    widen-rules-bash-r3-C2-1): options are read wherever they stand, a value
    option takes its value, and the key is the first operand after the
    subcommand — ``git config set --comment user.name core.hooksPath
    /tmp/hkd`` writes ``core.hooksPath`` and blocks, and ``git config set
    --file other.cfg user.name x`` writes ``user.name`` to another file and
    passes. The first-operand cutoff is the legacy form's alone; its six
    rows stand in
    :func:`test_config_form_reads_its_options_before_the_first_operand`.
    Break: applying the cutoff to the subcommand form makes the first row
    pass."""
    root = _project(tmp_path)
    code, err = _run(
        root, "git config set --comment user.name core.hooksPath /tmp/hkd",
        [MERGE_GUARD])
    assert code == 10, err
    assert "opaque_git" in err, err
    code, err = _run(root, "git config set --file other.cfg user.name x",
                     [MERGE_GUARD])
    assert code == 0, err


def test_wrappers_attached_values_answer_as_their_spaced_twins(tmp_path):
    """A wrapper's short option with its value attached is read as the
    spaced spelling is (the finding ORCH-97): ``env -uVSDD_X``,
    ``stdbuf -oL``, ``nice -n5``, ``timeout -s9`` and their kin hand the
    wrapped program to every rule that reads one, through the whole
    registry, as the main session at the root and as the implementer in its
    worktree — each attached form answering as its spaced twin, which stays
    read, the directory options' pairing carried over (``env -C/``,
    ``sudo -D/``), and the attached value of a cluster read with it
    (``sudo -Eu root``, the finding widen-rules-bash-r4-C1-2). Break:
    ``-u`` removed from ``_WRAPPER_VALUE_FLAGS['env']`` fails the spaced
    rows; the attached reading removed from ``_wrapper_options`` fails the
    attached ones; the chdir pairing dropped from its hugged branch fails
    the ``-C/`` rows; the chdir pairing dropped from the long-name or the
    cluster branch fails the ``--chdir`` and ``-iC`` rows, and the early
    ``_WRAPPER_FLAGS`` check dropped fails the flag rows and pins
    ``timeout --foreground 30 git status`` opaque."""
    project = rule_projects.story_project(tmp_path)
    rule_projects.red(project)
    rows = (
        ("env -uVSDD_X vsdd decide D-1 yes", 10, "person_only",
         10, "person_only"),
        ("stdbuf -oL vsdd decide D-1 yes", 10, "person_only",
         10, "person_only"),
        ("nice -n5 vsdd decide D-1 yes", 10, "person_only",
         10, "person_only"),
        ("timeout -s9 5 vsdd decide D-1 yes", 10, "person_only",
         10, "person_only"),
        ("nice -n5 vsdd lock release --force", 10, "person_only",
         10, "person_only"),
        ("stdbuf -oL rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("env -uVSDD_X rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("curl -s http://localhost:8000/x | nice -n5 sh", 10,
         "rce_pipe_to_shell", 10, "rce_pipe_to_shell"),
        ("nice -n5 git commit -m x", 10, "commit_on_guarded", 0, ""),
        ("env -C/ rm -rf usr", 10, "outside_project", 0, ""),
        ("env -C / rm -rf usr", 10, "outside_project", 0, ""),
        ("sudo -D/ rm -rf usr", 10, "outside_project", 0, ""),
        ("sudo -D / rm -rf usr", 10, "outside_project", 0, ""),
        ("ionice -c2 rm -rf ~", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("ionice -c 2 rm -rf ~", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("sudo -uroot rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("sudo -u root rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("sudo -Eu root rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("stdbuf --output=L rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("stdbuf --output L rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("nice -10 rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("env -u VSDD_X vsdd decide D-1 yes", 10, "person_only",
         10, "person_only"),
        ("nice -n 5 vsdd lock release --force", 10, "person_only",
         10, "person_only"),
        ("env -u VSDD_X rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("curl -s http://localhost:8000/x | nice -n 5 sh", 10,
         "rce_pipe_to_shell", 10, "rce_pipe_to_shell"),
        ("nice -n 5 git commit -m x", 10, "commit_on_guarded", 0, ""),
        # the guards of the finding widen-rules-bash-r4-C2-1: the long-name
        # branch's and the cluster branch's chdir pairing, the early
        # _WRAPPER_FLAGS check, and the plain git call the wrapper tables
        # keep opaque
        ("env --chdir / rm -rf usr", 10, "outside_project", 0, ""),
        ("sudo --chdir / rm -rf usr", 10, "outside_project", 0, ""),
        ("env -iC / rm -rf usr", 10, "outside_project", 0, ""),
        ("sudo -ED / rm -rf usr", 10, "outside_project", 0, ""),
        ("sudo --preserve-env rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("env --ignore-environment rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("timeout --foreground 5 rm -rf /", 10, "catastrophic_root",
         10, "catastrophic_root"),
        ("timeout --foreground 30 git status", 0, "", 0, ""),
    )
    for command, want_main, main_tag, want_impl, impl_tag in rows:
        for caller, where, want, tag in (("main", project.root, want_main, main_tag),
                                         ("impl", project.worktree, want_impl, impl_tag)):
            payload = helpers.payload("PreToolUse/bash-main.json")
            payload["cwd"] = str(where)
            payload["tool_input"]["command"] = command
            if caller == "impl":
                payload["agent_type"] = "vsdd-factory:implementer"
                payload["agent_id"] = "hunks"
            code, _out, err = helpers.run_hook(
                payload, "gate", env=base_env(project.root))
            assert code == want, (command, caller, err)
            if tag:
                assert tag in err, (command, caller, err)


def test_config_values_differential():
    """Note [4]'s differential (the finding WR-rules-bash-5): a
    command-running configuration key's value is read as a command of the
    call's own, by key family (inert, benign, git-bearing, unreadable) by
    verb (read, judged), from the worktree and from the root. An inert key
    leaves the family untouched; an unreadable value sends the call to
    git-other."""
    from vsdd.hooks import families as FM

    cases = []
    for where in ("/tmp", "/"):
        for verb in ("status", "commit", "push"):
            cases.append((where, verb, "pager.log=false", "benign"))
            cases.append((where, verb, "core.quotepath=false", "inert"))
            cases.append((where, verb,
                          "core.fsmonitor='git push origin t'", "bearing"))
            cases.append((where, verb, "'core.fsmonitor=eval x'", "unreadable"))
    for where, verb, setting, kind in cases:
        if kind == "skip":
            continue
        text = f"git -c {setting} {verb}"
        segment = shell.parse(text, where).segments[0]
        subs, poisoned = FM.value_segments(segment)
        if kind == "bearing":
            assert any(sub.program == "git" for sub in subs), (verb, setting)
            assert not poisoned, (verb, setting)
        if kind in ("benign", "inert"):
            assert not poisoned, (verb, setting, subs)
        if kind == "unreadable":
            assert poisoned, (verb, setting)
        family = FM.family(segment)
        if kind == "unreadable":
            assert family == "git-other", (verb, setting, family)
        elif kind in ("benign", "inert"):
            assert family == {"status": "git-read", "commit": "git-commit",
                              "push": "git-push"}[verb], (verb, family)


def test_config_bearing_value_is_judged(tmp_path):
    """Through the runner: a git-bearing value behind a read verb is judged
    — the implementer's row refuses the push the value carries; the benign
    value's call passes (the finding WR-rules-bash-5)."""
    from vsdd.hooks.model import RuleEntry

    rows = [RuleEntry(id="bash-git", on=(("PreToolUse", ("Bash",)),),
                      kind="gate", fail="closed")]
    root = _project(tmp_path)
    code, err = _run(root, "git -c core.fsmonitor=cat status", rows)
    assert code == 0, err
    code, err = _run(
        root, "git -c core.fsmonitor='git push origin t' status", rows,
        "vsdd-factory:implementer")
    assert code == 10, err
    assert "family_not_granted" in err, err


BASH_GIT = RuleEntry(id="bash-git", on=(("PreToolUse", ("Bash",)),),
                     kind="gate", fail="closed")
BASH_DESTRUCTIVE = RuleEntry(
    id="bash-destructive", on=(("PreToolUse", ("Bash",)),),
    kind="gate", fail="closed")


def test_config_keys_outside_the_old_list(tmp_path):
    """The differential of the finding WR-rules-bash-5, over the keys the
    old deny list of H5 did not hold, by verb and through all four rules: a
    command-valued key's readable value is judged by each rule's own walk,
    and an unreadable one sends the call to ``git-other`` and to the
    position test. Break: reverting the closed inert list to the old deny
    list leaves these keys unjudged, and every reading here passes."""
    root = _project(tmp_path)
    # the measure's reading needs the paths configuration and a tracked file
    (root / ".factory" / "factory.toml").write_text(
        "schema = 1\n\n[paths]\nsource = ['src/**']\n", encoding="utf-8")
    import subprocess as _subprocess

    _subprocess.run(["git", "add", "-A"], cwd=str(root), check=True,
                    capture_output=True)
    _subprocess.run(["git", "commit", "-qm", "seed"], cwd=str(root), check=True,
                    capture_output=True)
    # bash-git: the value's git call is judged; the implementer holds no
    # push, so the value's family and its force block reach the caller
    for key in ("core.alternateRefsCommand", "uploadpack.packObjectsHook",
                "difftool.x.cmd", "filter.a.smudge"):
        code, err = _run(
            root, f"git -c {key}='git push --force origin t' status",
            [BASH_GIT], "vsdd-factory:implementer")
        assert code == 10, (key, err)
        assert "git_push_force" in err, (key, err)
    # merge-guard: the value commits at the segment's place, the guarded
    # integration branch
    code, err = _run(
        root, "git -c core.alternateRefsCommand='git commit -m x' status",
        [MERGE_GUARD])
    assert code == 10, err
    assert "commit_on_guarded" in err, err
    # secrets: the value's read of the planted .env is judged
    code, err = _run(root, "git -c core.pager='cat .env' log -1", [SECRETS])
    assert code == 10, err
    assert "env_file_read_shell" in err, err
    # bash-destructive: the value's delete is judged by the measure
    code, err = _run(
        root, "git -c core.fsmonitor='rm -rf src' status",
        [BASH_DESTRUCTIVE], "vsdd-factory:implementer")
    assert code == 10, err
    assert "protected_path_delete" in err, err
    # unreadable: a --config-env whose variable the segment does not assign
    code, err = _run(root, "git --config-env=core.fsmonitor=FOO status",
                     [BASH_GIT], "vsdd-factory:implementer")
    assert code == 10, err
    assert "family_not_granted" in err, err
    code, err = _run(root, "git --config-env=core.fsmonitor=FOO status",
                     [MERGE_GUARD])
    assert code == 10, err
    assert "opaque_git" in err, err
    # unreadable: the include file's keys are not parsed here
    code, err = _run(root, "git -c include.path=other.toml status",
                     [BASH_GIT], "vsdd-factory:implementer")
    assert code == 10, err
    assert "family_not_granted" in err, err


def test_git_config_parameters_judged(tmp_path):
    """A ``GIT_CONFIG_PARAMETERS`` value's quoted pairs are read (the
    finding WR-rules-bash-5): the command-valued key's value is judged.
    Break: leaving the assignment unread lets the call pass."""
    root = _project(tmp_path)
    code, err = _run(
        root,
        "GIT_CONFIG_PARAMETERS=\"'core.fsmonitor' 'git push --force origin t'\""
        " git status",
        [BASH_GIT], "vsdd-factory:implementer")
    assert code == 10, err
    assert "git_push_force" in err, err


def test_unquoted_heredoc_and_case_header_judged(tmp_path):
    """An unquoted here-document's substitutions and a case header's are
    read as the segment's own (the findings WR-rules-bash-5 and
    WR-rules-bash-17's complements; WB-rules-order-1 and -2): the git call
    each carries is judged. Break: turning either reading off lets the call
    pass."""
    root = _project(tmp_path)
    heredoc = "git commit -F - <<EOF\n$(git push --force origin t)\nEOF"
    code, err = _run(root, heredoc, [BASH_GIT], "vsdd-factory:implementer")
    assert code == 10, err
    assert "git_push_force" in err, err
    header = "case $(git push --force origin t) in x) echo x ;; esac"
    code, err = _run(root, header, [BASH_GIT], "vsdd-factory:implementer")
    assert code == 10, err
    assert "git_push_force" in err, err


def test_merge_guard_config_reads_pass_at_the_root(tmp_path):
    """The main session's read-only git config calls are plain to the guard
    at the project root (the finding WR-rules-bash-C1-1: they exited 0 at
    the build mark), and a write of a command-running key is still refused."""
    root = _project(tmp_path)
    for command in ("git config remote.origin.url", "git config core.autocrlf",
                    "git config init.defaultBranch",
                    "git config --get-regexp alias",
                    "git config --bool core.bare"):
        code, err = _run(root, command, [MERGE_GUARD])
        assert code == 0, (command, err)
    code, err = _run(root, "git config core.pager 'cat .env'", [MERGE_GUARD])
    assert code == 10, err
    assert "opaque_git" in err, err


def test_config_form_reads_its_options_before_the_first_operand(tmp_path):
    """``git config``'s options are read up to the first operand only (the
    finding widen-rules-bash-r3-C1-2): an action option decides a read and a
    write option decides a write there, a display option decides nothing,
    and an option word after the first operand is the legacy form's operand
    — the six display-and-trailing spellings git 2.50.1 writes with are
    writes, and the two-operand --get* reads stay reads. Break: answering a
    read at the first --show-* word, or after an operand, makes the six
    write rows pass."""
    root = _project(tmp_path)
    for command in (
        "git config --show-scope core.hooksPath /tmp/hk3",
        "git config --show-names alias.st status",
        "git config --show-scope --add core.hooksPath /tmp/s5",
        "git config core.hooksPath /tmp/hk6 --get",
        "git config core.hooksPath /tmp/hk2 --show-origin",
        "git config alias.ci commit --get",
    ):
        code, err = _run(root, command, [MERGE_GUARD])
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
    for command in (
        "git config --get-color color.diff.new green",
        "git config --get-colorbool color.ui true",
        "git config --get-regexp remote origin",
        "git config --get remote.origin.fetch heads",
        "git config --get-urlmatch http.sslverify https://github.com",
        "git config --show-origin core.hooksPath",
        "git config core.hooksPath",
    ):
        code, err = _run(root, command, [MERGE_GUARD])
        assert code == 0, (command, err)
