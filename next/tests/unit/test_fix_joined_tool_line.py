"""ORCH-530 (round fix-joined-tool-line-1): a driver line joined with another
command passes the hooks unmarked and undecided (the design, ORCH-2), the
tool's refusal then blamed the hooks, and the drive session stopped. The
refusal must say the true cause and the line to run again.

- (i)   `vsdd driver on` with no marker and standard input no terminal:
        exit 2; the message names `vsdd driver on`, 'one Bash call' and the
        caller marker, and no longer blames the hooks;
- (ii)  `vsdd driver pause <id>` the same, the line named with that id;
- (iii) the same two from a terminal: the terminal's sentence, no
        'one Bash call'; with a marker both commands answer exactly as on
        the base (the flag written, `changed`);
- (iv)  the design pinned: through the real hook runner the plain
        `vsdd driver on` gets the marker's rewrite and the decision ask, and
        `vsdd driver on && vsdd status --json` gets no rewrite, no decision
        and no block;
- (v)   the drive skill's failure section carries the one retry sentence,
        after the common words; the common words, the sentence on
        `vsdd driver off` and the two rule sentences of the file's head
        stand once each; `decide`'s file is byte for byte the base's.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import shlex

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit import story_ready
from tests.unit.test_skills_control_support import fold
from vsdd.cli import dispatch

SESSION = "s-9"

#: The old sentence, retired by this round: it names the wrong cause, and no
#: refusal of the driver may carry it any more.
OLD_BLAME = (
    "hooks must be active for this session (run the call inside the session, "
    "not from a terminal)"
)

#: The two rule sentences of the drive file's head (frame F-c and the rule
#: after it), pinned by other lints besides; they stand once each.
RULE_SH_LINE = (
    "An `sh` line is run as one Bash call that holds that line, its "
    "placeholders filled, and nothing else."
)
RULE_NO_RERUN = (
    "A line that is refused, denied or not approved is not run again in any "
    "other form: say which line was not approved and stop."
)

#: The common words of `## If something fails` (frame F-f, held by the lints).
COMMON_WORDS = (
    "A command that exits 127, exits with a code this page does not name, or "
    "prints no JSON object where `--json` was given, could not run: show what "
    "it printed and stop. Do not call `vsdd` another way, search for it, or "
    "do its work by hand. If a hook blocks a call, do what its `Instead:` "
    "line says."
)

#: The section's own driver-off sentence.
OFF_SENTENCE = (
    "When a failure this section names stops the loop after step 1 "
    "succeeded, run `vsdd driver off`; the pause of step 3 is no failure and "
    "leaves the flag paused."
)

#: The retry sentence this round adds (the entry's (c), word for word).
RETRY_SENTENCE = (
    "A `vsdd driver` line that exits 2 and says its call carried no caller "
    "marker was not run alone: run that one line again as its own Bash call, "
    "once; if it says so a second time, show what it printed and stop."
)

#: sha256 of skills/decide/SKILL.md, pinned on 2026-12-05 at the round's
#: base b6dd1edb (its whole body is character-pinned by landed tests; this
#: digest freezes it so the byte-for-byte sameness this round promises is
#: readable in a shipped tree, where no git object lies beside it).
DECIDE_SHA256 = "c8716862964a6500ed0e0e5485867a8366ccd27d4718228a7b29022ffb7ea714"


def _project(tmp_path):
    return story_ready.make_project(tmp_path / "pro j é")


def _run_driver(root, *words, tty=False, marker_key=None):
    """One in-process run of the real dispatcher; (exit, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    environ = {"PATH": "/usr/bin:/bin", "HOME": str(root.parent)}
    if marker_key is not None:
        environ["VSDD_CALLER"] = marker_key
    code = dispatch.main(
        ["-C", str(root), *words, "--json"], stdout=out, stderr=err,
        stdin_tty=tty, environ=environ,
    )
    return code, out.getvalue(), err.getvalue()


# --- (i), (ii): the refusal of a session's call without a marker -----------


def test_driver_on_without_marker_names_the_line_and_one_bash_call(tmp_path):
    root = _project(tmp_path)
    code, _out, err = _run_driver(root, "driver", "on")
    assert code == 2, err
    assert "vsdd driver on" in err, err
    assert "one Bash call" in err, err
    assert "caller marker" in err, err
    assert OLD_BLAME not in err, err


def test_driver_pause_without_marker_names_the_line_with_its_id(tmp_path):
    root = _project(tmp_path)
    code, _out, err = _run_driver(root, "driver", "pause", "D-1")
    assert code == 2, err
    assert "vsdd driver pause D-1" in err, err
    assert "one Bash call" in err, err
    assert "caller marker" in err, err
    assert OLD_BLAME not in err, err


def test_driver_pause_spells_the_id_as_one_parsable_shell_word(tmp_path):
    """fix-joined-tool-line-C1-1: the id the refusal spells out is one shell
    word (shlex.quote), so the line it tells the session to run again parses
    whatever characters the id holds, and holds no line break."""
    root = _project(tmp_path)
    code, _out, err = _run_driver(root, "driver", "pause", "D'1")
    assert code == 2, err
    spoken = re.search(r"run `([^`]+)` again", err)
    assert spoken, err
    assert "\n" not in spoken.group(1), spoken.group(1)
    assert shlex.split(spoken.group(1)) == ["vsdd", "driver", "pause", "D'1"], (
        spoken.group(1)
    )


def test_driver_pause_id_holding_a_backtick_names_the_placeholder(tmp_path):
    """fix-joined-tool-line-C1-1 part 2: an id whose word holds a backtick
    would end the refusal's own quoting — the span of `run `...` again`
    would stop inside the id — so the line names the placeholder instead,
    and the whole message stays one parsable sentence."""
    root = _project(tmp_path)
    code, _out, err = _run_driver(root, "driver", "pause", "D`1")
    assert code == 2, err
    spoken = re.search(r"run `([^`]+)` again", err)
    assert spoken, err
    assert "`" not in spoken.group(1), spoken.group(1)
    assert shlex.split(spoken.group(1))[:3] == ["vsdd", "driver", "pause"]


def test_driver_pause_id_holding_a_line_break_spells_one_line(tmp_path):
    """fix-joined-tool-line-C1-1 part 3: a line break inside an id is folded
    away, and the refusal keeps one line, its span one shell word."""
    root = _project(tmp_path)
    code, _out, err = _run_driver(root, "driver", "pause", "D\n1")
    assert code == 2, err
    spoken = re.search(r"run `([^`]+)` again", err)
    assert spoken, err
    assert "\n" not in spoken.group(1), spoken.group(1)
    assert shlex.split(spoken.group(1)) == ["vsdd", "driver", "pause", "D 1"], (
        spoken.group(1)
    )


def test_driver_pause_without_an_id_spells_the_placeholder_line(tmp_path):
    """fix-joined-tool-line-C1-2: pause with no id at all names the line with
    its placeholder, so the branch is seen by a test."""
    root = _project(tmp_path)
    code, _out, err = _run_driver(root, "driver", "pause")
    assert code == 2, err
    assert "vsdd driver pause <decision id>" in err, err
    assert "one Bash call" in err, err
    assert "caller marker" in err, err
    assert OLD_BLAME not in err, err


# --- (iii): a terminal keeps its sentence; a marked call answers as ever ----


def test_terminal_call_keeps_the_terminal_sentence(tmp_path):
    root = _project(tmp_path)
    code, _out, err = _run_driver(root, "driver", "on", tty=True)
    assert code == 2, err
    assert "one Bash call" not in err, err
    assert "caller marker" in err, err
    code, _out, err = _run_driver(root, "driver", "pause", "D-1", tty=True)
    assert code == 2, err
    assert "one Bash call" not in err, err
    assert "caller marker" in err, err


def test_marked_calls_answer_as_on_the_base(tmp_path):
    from vsdd.state.driver import driver_read
    from vsdd.state.decisions import decision_open

    root = _project(tmp_path)
    from tests.unit.caller_markers import write as write_marker

    key = write_marker(root, session_id=SESSION)
    code, out, err = _run_driver(root, "driver", "on", marker_key=key)
    assert code == 0, err
    reply = json.loads(out)
    assert reply["ok"] is True and reply["changed"] is True, reply
    assert reply["driver"]["state"] == "on", reply
    assert reply["error"] == "", reply

    opened = decision_open(root, cycle="c-1", kind="spec", packet="# spec")
    ident = str(opened["id"])
    key = write_marker(root, session_id=SESSION)
    code, out, err = _run_driver(root, "driver", "pause", ident, marker_key=key)
    assert code == 0, err
    reply = json.loads(out)
    assert reply["ok"] is True and reply["changed"] is True, reply
    assert reply["driver"]["state"] == "paused", reply
    assert reply["driver"]["at"] == ident, reply
    assert driver_read(root).get("session") == SESSION


# --- (iv): the design pinned — the marker is not widened -------------------


def test_runner_marks_the_plain_call_and_not_the_joined_one(tmp_path):
    project = helpers.make_project(tmp_path)
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {"command": "vsdd driver on"}
    code, out, err = helpers.run_hook(payload, "gate", env=base_env(project))
    assert code == 0, err
    rendered = json.loads(out)["hookSpecificOutput"]
    assert rendered["permissionDecision"] == "ask", out
    assert "VSDD_CALLER=" in rendered["updatedInput"]["command"], out
    assert len(helpers.root_markers(project)) == 1

    joined = helpers.payload("PreToolUse/bash-main.json")
    joined["cwd"] = str(project)
    joined["tool_input"] = {"command": "vsdd driver on && vsdd status --json"}
    code, out, err = helpers.run_hook(joined, "gate", env=base_env(project))
    assert code == 10, err
    assert "gate-guard/not_alone" in err
    assert out == "", out  # no rewrite, no decision
    assert len(helpers.root_markers(project)) == 1  # no second marker


# --- (v): the drive skill's retry, and decide untouched --------------------


def _body():
    from tests.unit.test_skills_control_support import skill

    return skill("drive")[1]


def test_drive_failure_section_carries_the_retry(tmp_path):
    body = _body()
    head, _sep, tail = body.partition("## If something fails")
    assert head and tail.strip(), body
    folded_common, folded_retry = fold(COMMON_WORDS), fold(RETRY_SENTENCE)
    folded_off, folded_tail = fold(OFF_SENTENCE), fold(tail)
    assert folded_retry in folded_tail, tail  # RED FIRST on the base
    assert folded_tail.index(folded_retry) > folded_tail.index(folded_common)
    for sentence in (folded_common, folded_off, fold(RULE_SH_LINE), fold(RULE_NO_RERUN)):
        assert fold(body).count(sentence) == 1, sentence


def test_decide_skill_is_the_bases_byte_for_byte(tmp_path):
    from tests.unit.test_skills_control_support import SKILLS

    digest = hashlib.sha256((SKILLS / "decide" / "SKILL.md").read_bytes()).hexdigest()
    assert digest == DECIDE_SHA256, digest
