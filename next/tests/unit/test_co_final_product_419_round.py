"""Round co-final-product-419's last pass: the token pass alone.

The unit's round built two things — the token pass of
co-final-product-120-r2-C1-5 (``_token_spans``, joined to the mask in
``_redact_spans``) and ORCH-1077's reading of a header name closed by a
quote and of a header line carried by a backslash. The ruled second pass
takes ORCH-1077's build out again (its two shapes stand in the named limit
H76 for a builder after 1.0) and keeps the token pass: the token formats
are read over the text as it came and what they match is masked, also where
an earlier rule took the scheme word (a header's one-word value, a flag's
or an assignment's value, a basic-auth pair) and where two tokens touch;
adjacent marks may become one (co-final-product-419-C1-5, way (a)).

As the ruling orders, the file holds: the scheme word behind every header
name with a line feed and with a carriage return and line feed before
sixteen or more token characters, masked whole, and with fifteen left as the
base leaves it; one line of each kind of the report's 3 (b) (a flag's, an
equal flag's, an assignment's and a basic-auth pair's scheme word before a
line end and a token) as masked; a floor of its own, over the lines the
token pass reaches, where the tree's masked set holds the base pipeline's;
and the cost of the report's three run shapes at 1,000,000 characters under
5 s, each a child of its own under 4 GiB and 60 s (measured worst 0.86 s).

Every secret-shaped string is built from parts at the test's run."""

from pathlib import Path
import os
import subprocess
import sys
import time

import pytest

from vsdd.events import redact

# The eight names the header rule knows: (?:x-)?(api-key|authorization|
# cookie|auth-token), case-insensitive.
_NAMES = (
    "Authorization",
    "x-Authorization",
    "Cookie",
    "x-Cookie",
    "Api-Key",
    "x-Api-Key",
    "Auth-Token",
    "x-Auth-Token",
)

# A made-up token of 25 characters (the Bearer token rule asks 16 or more),
# and one of 15 (below the rule's floor, so a mask over it is the header
# rule's alone, never the token rule's).
_LONG_TOKEN = "w" + "q7" * 12
_SHORT_CRED = "-".join(["bX9", "kQ4", "vAl", "ue7"])

_LINE_ENDS = (("lf", chr(10)), ("crlf", chr(13) + chr(10)))


@pytest.mark.parametrize("name", _NAMES)
@pytest.mark.parametrize("sep", [chr(10), chr(13) + chr(10)], ids=["lf", "crlf"])
def test_scheme_word_alone_behind_the_colon_lets_the_token_rule_reach(name, sep):
    text = name + ": Bearer" + sep + _LONG_TOKEN
    out = redact(text)
    assert out == name + ": <redacted>"


@pytest.mark.parametrize("name", _NAMES)
@pytest.mark.parametrize("sep", [chr(10), chr(13) + chr(10)], ids=["lf", "crlf"])
def test_fifteen_token_characters_are_left_as_the_base_leaves_them(name, sep):
    # the boundary of the rule: fifteen token characters behind the scheme
    # word stay visible, exactly where the base 95cb8756 leaves them
    text = name + ": Bearer" + sep + _SHORT_CRED
    assert redact(text) == name + ": <redacted>" + sep + _SHORT_CRED


# ---- this pass: the token pass over the text as given, pinned (C1-5) ---------


def test_a_flag_s_scheme_word_with_the_token_on_the_next_line_masks_it():
    text = "tool --token Bearer\n" + _LONG_TOKEN
    assert redact(text) == "tool --token <redacted>"


def test_an_equal_flag_s_scheme_word_with_the_token_on_the_next_line_masks_it():
    text = "tool --token=Bearer\n" + _LONG_TOKEN
    assert redact(text) == "tool --token=<redacted>"


def test_an_assignment_s_scheme_word_with_the_token_on_the_next_line_masks_it():
    text = "PASSWORD=Bearer\n" + _LONG_TOKEN
    assert redact(text) == "PASSWORD=<redacted>"


def test_a_basic_auth_pair_s_scheme_word_with_the_token_on_the_next_line_masks_it():
    # the report's 3 (b): the pair's password part carries the scheme word,
    # the credential rides behind the line end, and the pair's name shows
    text = "curl -u user:Bearer\n" + _LONG_TOKEN
    assert redact(text) == "curl -u user:<redacted>"


def test_a_forge_token_joined_to_an_sk_token_is_one_mark():
    # two token formats touching are masked as one; the base 95cb8756 masked
    # the two bodies apart (it answers '<redacted>' + '-' + 36 letters here)
    body36 = "a" * 36
    assert redact("ghp_" + body36 + "sk-" + body36) == "<redacted>"


def test_a_token_the_base_cut_in_part_shows_no_tail():
    # the base cut the sk- body at its own pattern's edge and left the AKIA
    # and the long run standing behind it; the pass over the text as given
    # takes the whole form at once
    akia = "AK" + "IA"
    text = "-Hsk-" + "a" * 20 + akia + "B" * 16 + "c" * 27 + "://h/x"
    assert redact(text) == "-H<redacted>://h/x"


# ---- this pass: a floor of its own over the token pass's lines ---------------


def test_the_round_s_floor_holds_over_lines_the_token_pass_reaches():
    import vsdd.events as events
    from tests.unit.test_events import _base_redact_covered, _marked

    lines = []
    for name in _NAMES:
        for _, sep in _LINE_ENDS:
            lines.append(name + ": Bearer" + sep + _LONG_TOKEN)
            lines.append(name + ": " + _SHORT_CRED + sep + "Bearer" + sep + _LONG_TOKEN)
    for lead in (
        "tool --token Bearer",
        "tool --token=Bearer",
        "PASSWORD=Bearer",
        "export API_KEY=Bearer",
        "curl -u user:Bearer",
    ):
        lines.append(lead + chr(10) + _LONG_TOKEN)
    body36 = "a" * 36
    lines.append("ghp_" + body36 + "sk-" + body36)
    lines.append("ghp_" + body36 + body36)

    checked = 0
    for line in lines:
        if not events._token_spans(line):
            continue
        out, claimed = events._redact_spans(line)
        base_cover = set()
        for atom in _base_redact_covered(line)[1]:
            if isinstance(atom, tuple):
                base_cover.update(atom)
        tree_cover = set()
        for start, end in claimed:
            tree_cover.update(range(start, end))
        missing = base_cover - tree_cover
        assert not missing, (line, sorted(missing)[:5])
        # the answer is bound to the spans the tree claims, recomputed here and
        # not by the tree's own rebuild, so the break row
        # r419-rebuild-drops-the-base-spans (the base's spans dropped from the
        # mask while the span list still claims them) turns this red
        assert out == _marked(line, claimed), line
        assert events.redact(line) == out, line
        checked += 1
    assert checked > 20


# ---- this pass: the report's three run shapes at the cost bound --------------

# The three run shapes of the co-final-product-419-C2-1 entry: a run of
# quote-closed names on one line in the double-quote spelling and in the
# escaped-double-quote spelling, and lines that each hold a header behind an
# escaped quote and end in a backslash. Ordinary words throughout, built
# from parts; the pieces are repeated to about 1,000,000 characters.
_RUN_SHAPE_PIECES = (
    '"' + "Cookie" + '": a ',
    "\\" + '"' + "Cookie" + "\\" + '"' + ': a ',
    "\\" + '"' + "Authorization: x " + "\\" + chr(10),
)
_SIZE = 1_000_000
_BOUND_SECONDS = 5.0
# (ORCH-2216) The child is bounded as the hooks tests' helper bounds one (ORCH-1717): the 4 GiB
# limit where the platform takes the setting (macOS refuses it), its own peak answered and held
# against the same 4 GiB everywhere; a child bounded in neither way ends itself loudly.
_CHILD_SOURCE = (
    "import resource, sys\n"
    "bound_taken = True\n"
    "try:\n"
    "    resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))\n"
    "except (ValueError, OSError):\n"
    "    bound_taken = False\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "from vsdd.events import redact\n"
    "redact(sys.argv[2] * int(sys.argv[3]))\n"
    "peak = 0\ntry:\n    lines = open('/proc/self/status').readlines()\n"
    "except FileNotFoundError:\n    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss\n"
    "    if sys.platform == 'darwin': peak //= 1024\n"
    "else:\n    for line in lines:\n        if line.startswith('VmHWM'): peak = int(line.split()[1])\n"
    "if not bound_taken and peak <= 0:\n    sys.exit('no bound taken and no peak read')\n"
    "print(peak)\n"
)


@pytest.mark.parametrize("piece", _RUN_SHAPE_PIECES, ids=["dq", "escaped-dq", "carry-chain"])
def test_the_report_s_three_run_shapes_answer_promptly(piece):
    import vsdd.events as events

    plugin_py = str(Path(events.__file__).resolve().parents[1])
    count = _SIZE // len(piece)
    assert len(piece) * count >= 990_000
    began = time.monotonic()
    try:
        done = subprocess.run(
            [sys.executable, "-B", "-c", _CHILD_SOURCE, plugin_py, piece, str(count)],
            timeout=60,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
            check=True, stdout=subprocess.PIPE, text=True,
        )
    except subprocess.TimeoutExpired as err:
        pytest.fail("the shape did not finish in 60 s: %r" % err)
    spent = time.monotonic() - began
    assert spent < _BOUND_SECONDS, (piece, spent)
    assert 0 < int(done.stdout.split()[-1]) * 1024 <= 4 << 30, (piece, done.stdout)
