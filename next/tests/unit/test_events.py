"""The event log writer and reader (hooks.md 2.12)."""

import json
import re
import threading
import time
from pathlib import Path

import pytest

from vsdd.events import (
    EVENT_SCHEMA,
    EventLog,
    EventError,
    AUTH_USER_RE,
    FLAG_EQ_SECRET_RE,
    FLAG_SPACE_SECRET_RE,
    SECRET_NAME_RE,
    TOKEN_PATTERNS,
    _HEADER_FLOOR_RE,
    _HEADER_PREFIX_RE,
    _auth_user_cuts,
    _flag_eq_cuts,
    _flag_space_cuts,
    _header_value_span,
    cut_command,
    events_dir_for,
    redact,
)

# Every \s character, and the 26 of them that are no blank, tab or line
# feed (co-final-product-120-C2-1, Z2). Built from the class, never spelled.
_SEPS_ALL = [chr(c) for c in range(0x110000) if chr(c).isspace()]
_SEPS_NO_BLANK = [sep for sep in _SEPS_ALL if sep not in " \t\n"]
assert len(_SEPS_ALL) == 29 and len(_SEPS_NO_BLANK) == 26


@pytest.fixture
def log(tmp_path: Path) -> EventLog:
    return EventLog(tmp_path / "events", "sess-1")


class TestWriteRead:
    def test_line_carries_the_required_fields(self, log, tmp_path):
        log.log("rule.block", severity="block", rule="tests-first", code="no_red_evidence")
        assert len(list((tmp_path / "events").glob("*.jsonl"))) == 1
        event = log.read()[0]
        assert event["v"] == 1
        assert event["ts"].endswith("Z") and "T" in event["ts"]
        assert event["type"] == "rule.block"
        assert event["severity"] == "block"
        assert event["session_id"] == "sess-1"
        assert event["rule"] == "tests-first"

    def test_daily_file_name_is_the_utc_date(self, log, tmp_path):
        import datetime as dt

        log.log("session.start", source="test")
        today = dt.datetime.now(dt.timezone.utc).date()
        assert (tmp_path / "events" / f"{today.isoformat()}.jsonl").is_file()

    def test_reader_skips_torn_lines(self, log, tmp_path):
        log.log("session.start")
        path = next((tmp_path / "events").glob("*.jsonl"))
        with open(path, "a", encoding="utf-8") as fh:
            fh.write('{"v":1,"broken":\n')
        assert len(log.read()) == 1

    def test_read_on_a_fresh_directory_is_empty(self, log):
        assert log.read() == []

    def test_concurrent_appends_do_not_interleave(self, tmp_path):
        log = EventLog(tmp_path / "events", "s")
        n_threads, per_thread = 8, 25

        def worker(tag: int) -> None:
            for i in range(per_thread):
                log.log("step.recorded", tag=tag, index=i)

        threads = [threading.Thread(target=worker, args=(t,)) for t in range(n_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert len(log.read()) == n_threads * per_thread


class TestValidation:
    def test_type_must_be_dotted(self, log):
        with pytest.raises(EventError):
            log.build("undotted", "info")

    def test_severity_must_be_in_the_list(self, log):
        with pytest.raises(EventError):
            log.build("rule.block", "fatal")

    def test_session_id_must_not_be_empty(self, tmp_path):
        with pytest.raises(EventError):
            EventLog(tmp_path, "   ").build("session.start")

    def test_session_id_must_be_a_string(self, tmp_path):
        """CATCHUP-R7: admitting a null session_id in the schema opened the writer to
        None, which nothing reported; the writer keeps its strict non-empty string."""
        with pytest.raises(EventError):
            EventLog(tmp_path, None).build("session.start")
        with pytest.raises(EventError):
            EventLog(tmp_path, 7).build("session.start")
        # And nothing was written: the refusal happens before any line exists.
        assert not (tmp_path / "events").exists() or not list((tmp_path / "events").glob("*.jsonl"))

    def test_schema_constant_declares_the_contract(self):
        assert EVENT_SCHEMA["$id"] == "event.schema.json"
        assert EVENT_SCHEMA["required"] == ["v", "ts", "type", "severity", "session_id"]


class TestReaderAdmitsLauncherLines:
    """SL1-05: the schema the command prints must admit the lines the shell
    launcher writes — a whole-second ts and a null session_id — while the
    Python writer keeps its own strict millisecond form."""

    LAUNCHER_LINE = {
        "v": 1,
        "ts": "2026-11-24T09:31:05Z",
        "type": "runner.launch_failed",
        "severity": "error",
        "session_id": None,
        "code": "py_floor",
        "mode": "gate",
    }

    def test_launcher_written_line_validates(self):
        from vsdd.schema import validate

        assert validate(dict(self.LAUNCHER_LINE), EVENT_SCHEMA) == []

    def test_whole_second_and_millisecond_both_admitted(self):
        from vsdd.events import _TS_READ_RE

        # The shipped schema file carries no "pattern" (the checker subset does not
        # enforce it): the writer applies its own millisecond form in build(), and
        # the log's admitted shape is the module's read pattern, both forms included.
        assert _TS_READ_RE.fullmatch("2026-11-24T09:31:05.123Z")
        assert _TS_READ_RE.fullmatch("2026-11-24T09:31:05Z")
        assert _TS_READ_RE.fullmatch("2026-11-24 09:31:05") is None

    def test_writer_keeps_the_millisecond_form(self, log):
        event = log.build("session.start")
        assert event["ts"].endswith("Z")
        assert "." in event["ts"]

    def test_writer_session_id_stays_a_string(self, log):
        event = log.build("session.start")
        assert event["session_id"] == "sess-1"


class TestHygiene:
    def test_redact_masks_secret_shaped_pairs(self):
        assert redact("AWSECRET_KEY=hunter2 and the rest") == "AWSECRET_KEY=<redacted> and the rest"

    def test_redact_masks_common_tokens(self):
        text = "token ghp_" + "a" * 36 + " done"
        assert redact(text) == "token <redacted> done"

    def test_command_cut_to_two_hundred_characters(self):
        assert cut_command("x" * 500) == "x" * 199 + "…"

    def test_logged_command_is_cut_and_redacted(self, log, tmp_path):
        secret = "GH_TOKEN=" + "z" * 300
        log.log("runner.slow", command=secret)
        event = log.read()[0]
        # Redaction runs before the cut: no secret material survives at all,
        # and the line stays inside the command budget.
        assert len(event["command"]) <= 200
        assert "z" * 100 not in event["command"]
        assert "<redacted>" in event["command"]

    def test_none_fields_are_dropped(self, log, tmp_path):
        log.log("session.start", source=None, reason="test")
        event = log.read()[0]
        assert "source" not in event
        assert event["reason"] == "test"


class TestCaps:
    def test_four_kb_cap_keeps_required_fields(self, tmp_path):
        log = EventLog(tmp_path / "events", "s")
        huge = "y" * 9000
        log.log("runner.slow", detail=huge, extra=huge, more=huge, notes=huge)
        raw = (tmp_path / "events").glob("*.jsonl")
        line = next(iter(raw)).read_text(encoding="utf-8").strip()
        assert len(line.encode("utf-8")) <= 4096
        event = json.loads(line)
        for key in ("v", "ts", "type", "severity", "session_id"):
            assert key in event

    def test_twenty_mb_day_cap_silences_info_but_not_blocks(self, tmp_path):
        directory = tmp_path / "events"
        log = EventLog(directory, "s")
        log.log("session.start")  # creates today's file
        # Pad the day file past the cap directly: the 4 KB line cap would
        # shrink padded events, so the size pressure comes from real lines.
        day_file = next(iter(directory.glob("*.jsonl")))
        with open(day_file, "a", encoding="utf-8") as fh:
            pad = json.dumps({"v": 1, "ts": "t", "type": "x.y", "severity": "info", "session_id": "s", "blob": "z" * 1024}, separators=(",", ":"))
            for _ in range(21 * 1024):
                fh.write(pad + "\n")
        assert log.log("session.start", source="again") is False  # silenced
        assert log.log("rule.block", severity="block", rule="r") is True
        events = [e for e in log.read() if e["type"] != "x.y"]  # skip the padding
        assert [("session.start", None), ("rule.block", None)] == [
            (e["type"], e.get("source")) for e in events
        ]


class TestPrune:
    def test_old_files_removed_recent_kept(self, log, tmp_path):
        import datetime as dt

        log.log("session.start")
        day = dt.datetime.now(dt.timezone.utc).date()
        old = tmp_path / "events" / f"{(day - dt.timedelta(days=40)).isoformat()}.jsonl"
        old.write_text('{"v":1}\n', encoding="utf-8")
        not_daily = tmp_path / "events" / "handmade.jsonl"
        not_daily.write_text("{}\n", encoding="utf-8")
        removed = log.prune(retention_days=30)
        assert removed == [old.name]
        assert old.exists() is False
        assert not_daily.exists() is True
        assert len(log.read()) == 1


class TestOverride:
    def test_env_override_directory(self, tmp_path, monkeypatch):
        monkeypatch.setenv("VSDD_EVENTS_DIR", str(tmp_path / "elsewhere"))
        assert events_dir_for(tmp_path) == tmp_path / "elsewhere"

    def test_no_env_uses_the_state_store(self, tmp_path, monkeypatch):
        monkeypatch.delenv("VSDD_EVENTS_DIR", raising=False)
        assert events_dir_for(tmp_path) == tmp_path / ".factory" / "local" / "events"


class TestWriterValidatesAgainstTheSchema:
    """build() validates every event against EVENT_SCHEMA itself, so the
    documented schema cannot drift from what the writer accepts (hooks.md
    2.12) — and the schema carries real machine-readable values."""

    def test_non_integer_ms_is_refused(self, log):
        with pytest.raises(EventError, match="ms"):
            log.build("rule.block", ms="not-an-int")

    def test_non_string_agent_type_is_refused(self, log):
        with pytest.raises(EventError, match="agent_type"):
            log.build("rule.block", agent_type=42)

    def test_written_line_passes_event_schema(self, log, tmp_path):
        from vsdd.schema import validate

        log.log("rule.block", severity="block", rule="tests-first", ms=12, command="cargo test")
        (line,) = log.read()
        assert validate(line, EVENT_SCHEMA) == []

    def test_ts_pattern_compiles_and_matches_a_written_ts(self, log, tmp_path):
        from vsdd.events import _TS_RE

        log.log("session.start")
        (line,) = log.read()
        # The writer's own strict millisecond form, applied by build() on top of the schema.
        assert _TS_RE.fullmatch(line["ts"]), line["ts"]

    def test_v_is_enumerated(self):
        assert EVENT_SCHEMA["properties"]["v"]["enum"] == [1]


class TestRedaction:
    def test_quoted_value_with_spaces_is_masked_whole(self):
        assert redact('PASSWORD="correct horse battery staple"') == "PASSWORD=<redacted>"
        assert redact("API_KEY='abc def ghi'") == "API_KEY=<redacted>"

    def test_flag_values_are_masked(self):
        assert redact("--password hunter2") == "--password <redacted>"
        assert redact("--password=hunter2") == "--password=<redacted>"
        assert redact("--api-token=abc123") == "--api-token=<redacted>"

    def test_basic_auth_user_is_masked(self):
        assert redact("curl -u admin:s3cr3tpass") == "curl -u admin:<redacted>"

    def test_secret_header_lines_are_masked(self):
        assert redact("X-Api-Key: supersecret") == "X-Api-Key: <redacted>"

    def test_detail_leaves_are_redacted_recursively(self, log):
        event = log.build(
            "rule.block",
            detail={"command": "GH_TOKEN=supersecretvalue123", "notes": ["COOKIE=stealth-mode"],
                    "count": 2},
        )
        assert event["detail"]["command"] == "GH_TOKEN=<redacted>"
        assert event["detail"]["notes"] == ["COOKIE=<redacted>"]
        assert event["detail"]["count"] == 2


def _auth_rule_sub(text: str) -> str:
    """The rule's own substitution, kept flag and masked value: the rule has
    two arms since ORCH-2267 — the short spellings (`-u`, `-U`, groups 1 and
    2) and the long spellings followed by blanks (`--user`, `--proxy-user`,
    groups 3 and 4) — so the flag group differs by arm."""
    return AUTH_USER_RE.sub(
        lambda m: (m.group(1) if m.group(1) is not None else m.group(3)) + "<redacted>", text
    )


class TestBasicAuthLongSpellingMasked:
    """ORCH-2267: the value behind the long spelling of the basic-auth flag
    followed by a blank is masked, with a user name and without one behind
    the colon's place the base keeps (the named limit: without a user name
    every spelling but the long one joined by '=' still shows, by kind).
    Every value is made up here from parts at run time."""

    USER = "al" + "ice"
    VALUE = "p" + "W8" + "x9" + "qR" + "2"

    FLAGS = (("user", "-u", "--user"), ("proxy-user", "-U", "--proxy-user"))

    def _command(self, flag_short, flag_long, spelling, with_user):
        pair_user = self.USER + ":" + self.VALUE if with_user else ":" + self.VALUE
        if spelling == "short-blank":
            pair = flag_short + " " + pair_user
        elif spelling == "short-attached":
            pair = flag_short + pair_user
        elif spelling == "long-blank":
            pair = flag_long + " " + pair_user
        else:
            pair = flag_long + "=" + pair_user
        return "curl -sS " + pair + " -d x https://example.com/api"

    @pytest.mark.parametrize("with_user", [True, False], ids=["with-user", "without-user"])
    @pytest.mark.parametrize("spelling", ["short-blank", "short-attached", "long-blank", "long-equals"])
    @pytest.mark.parametrize("flag", ["user", "proxy-user"])
    def test_masked_through_redact(self, flag, spelling, with_user):
        flag_short, flag_long = dict(user=("-u", "--user"), proxy_user=("-U", "--proxy-user"))[
            flag.replace("-", "_")
        ]
        text = self._command(flag_short, flag_long, spelling, with_user)
        out = redact(text)
        if with_user or spelling == "long-equals":
            assert self.VALUE not in out, (text, out)
            assert "<redacted>" in out, (text, out)
        else:
            # the named limit of 1.0: without a user name the value stands
            assert self.VALUE in out, (text, out)

    def test_masked_through_the_event_log(self, log):
        for _flag_name, flag_short, flag_long in self.FLAGS:
            for spelling in ("short-blank", "short-attached", "long-blank", "long-equals"):
                text = self._command(flag_short, flag_long, spelling, True)
                log.log("rule.block", severity="block", command=text)
                event = log.read()[-1]
                assert event["command"].startswith("curl "), (spelling, event["command"])
                assert self.VALUE not in event["command"], (spelling, event["command"])
                assert "<redacted>" in event["command"], (spelling, event["command"])

    def test_limit_without_a_user_name_holds_in_the_event_log(self, log):
        for _flag_name, flag_short, flag_long in self.FLAGS:
            for spelling in ("short-blank", "short-attached", "long-blank"):
                text = self._command(flag_short, flag_long, spelling, False)
                log.log("rule.block", severity="block", command=text)
                event = log.read()[-1]
                assert self.VALUE in event["command"], (spelling, event["command"])

    def test_scan_equals_the_rule_on_the_long_spelling(self):
        url = "https://" + "ho" + "st.exam.pl" + "/p?q=1"
        texts = [
            "curl --user " + self.USER + ":" + self.VALUE + " " + url,
            "curl --proxy-user " + self.USER + ":" + self.VALUE + " " + url,
            "curl -u  --user " + self.USER + ":" + self.VALUE,
            "--user ser:" + self.VALUE,
            "curl --proxy-user ser:" + self.VALUE,
            "curl --user " + self.USER + ":" + self.VALUE + " --proxy-user " + self.USER + ":" + self.VALUE,
            # a short segment whose end meets a blank: the walk's backup is
            # clamped and the nested candidate behind it keeps its cut
            "-u" + "a" + "-u b:" + self.VALUE,
            # the glued secret-header name: the long arm's value stops
            # before the name, the walker with it (ORCH-2267's second stop)
            "--user https://host.example/p/q?x=1Proxy-Authorization: "
            + chr(10) + self.VALUE + "X-Api-Key:",
            "curl --user sam:v --USER w:Authorization:x",
            "x--user y:z --USER w:v",
        ]
        # the five gaps between a glued secret-bearing header's name and its
        # colon: the anchor takes the blank run before the colon, the walker
        # with it — rule and walk must answer equally on every gap
        # (co-final-product-452-r2)
        for gap in (":", ": ", chr(9) + ":", chr(9) + ": ", " :"):
            texts.append(
                "curl --user user:" + self.USER + "Proxy-Authorization" + gap + chr(10) + self.VALUE
            )
            texts.append(
                "curl --proxy-user user:" + self.USER + "X-Api-Key" + gap + chr(10) + self.VALUE
            )
        for text in texts:
            assert _auth_user_cuts(text), "the scan must cut where the rule matches"
            assert TestOnePassScansMatchTheirRules._answer(text, _auth_user_cuts(text)) == (
                _auth_rule_sub(text)
            ), text

    def test_glued_header_name_kept_standing_for_the_floor(self):
        # ORCH-2267's second stop: the long arm's value stops before the
        # secret-bearing header's name glued to the url's run, so the header
        # floor the user stage runs before still finds the name and masks
        # behind it — the mark keeps the base's mask on the line
        head = "w" * 20  # made up: the corpus shape's first atom
        val = "m" * 24  # made up: the atom behind the header's colon
        text = (
            head
            + "--user https://host.example/p/q?x=1Proxy-Authorization: "
            + chr(10)
            + val
            + "X-Api-Key:"
        )
        out = redact(text)
        assert val not in out, out
        assert "Authorization" in out, out
        assert "X-Api-Key" not in out, out


class TestHeaderValuesAreMaskedToTheirEnd:
    """ORCH-985: the value of a secret-bearing header is masked to the
    header's own end — the end of the line, or the quote that closes the
    argument the header stands in — not one word of it. Every
    credential-shaped string here is built from parts, never written whole."""

    @staticmethod
    def _cred() -> str:
        return "-".join(["bX9", "kQ4", "vAl", "ue7"])

    def test_scheme_word_and_credential_masked_together(self):
        cred = self._cred()
        for scheme in ("Basic", "Bearer", "Digest", "token"):
            out = redact("Authorization: " + scheme + " " + cred)
            assert scheme not in out, (scheme, out)
            assert cred not in out, (scheme, out)
            assert out == "Authorization: <redacted>"

    def test_proxy_and_x_prefixed_forms_mask_the_credential(self):
        cred = self._cred()
        assert redact("Proxy-Authorization: Bearer " + cred) == "Proxy-Authorization: <redacted>"
        assert redact("x-auth-token: " + cred) == "x-auth-token: <redacted>"

    @pytest.mark.parametrize("scheme", ["Basic", "Bearer", "Digest", "token"])
    @pytest.mark.parametrize("quote", ['"', "'"])
    def test_url_behind_the_quoted_argument_stands(self, scheme, quote):
        cred = self._cred()
        line = (
            "curl -sS -H " + quote + "Authorization: " + scheme + " " + cred + quote
            + " https://api.example.test/v1/repos"
        )
        out = redact(line)
        assert cred not in out
        assert "https://api.example.test/v1/repos" in out

    def test_cookie_header_loses_every_pair(self):
        pairs = "; ".join(
            name + "=" + value
            for name, value in zip(("bX9", "kQ4", "vAl"), ("v1", "v2", "v3"))
        )
        out = redact("Cookie: " + pairs)
        assert out == "Cookie: <redacted>"

    def test_two_pair_cookie_loses_both_pairs(self):
        first = "b" + "X" + "9" + "=" + "v" + "1"
        second = "k" + "Q" + "4" + "=" + "v" + "2"
        out = redact("Cookie: " + first + "; " + second)
        assert out == "Cookie: <redacted>"

    def test_word_internal_quote_does_not_close_the_argument(self):
        # a quote a word covers ('Bear"er') rides in the value, so the run
        # the one-word rule masked can never show again
        value = "Bear" + chr(34) + "er " + self._cred()
        out = redact("Authorization: " + value)
        assert self._cred() not in out

    def test_multiline_text_loses_only_the_headers_own_line(self):
        cred = self._cred()
        text = (
            "Authorization: Bearer " + cred
            + "\nGET /pub HTTP/1.1\nHost: example.test"
        )
        out = redact(text)
        assert "GET /pub HTTP/1.1" in out and "Host: example.test" in out
        assert cred not in out

    def test_event_log_detail_holds_no_credential(self, log):
        cred = self._cred()
        command = (
            "curl -sS -H \"Authorization: Bearer " + cred
            + "\" https://api.example.test/x"
        )
        event = log.build("rule.block", detail={"command": command})
        assert cred not in event["detail"]["command"]
        assert "https://api.example.test/x" in event["detail"]["command"]


class TestRedactorCostsOnLongRuns:
    """co-final-product-99-C2-2: a run of a flag-name or secret-name word
    costs no more than its length. Measured on the base (422fda17, in
    process): '-token' to 8,000 characters 11.9 s, '--password' 12.7 s,
    'KEY' to 24,000 characters 2.1 s; with the possessive lookaheads every
    one is under 0.1 s."""

    @staticmethod
    def _run(word: str, target: int) -> str:
        return word * (target // len(word))

    @pytest.mark.parametrize("word", ["-token", "--password"])
    def test_long_flag_name_word_run_returns_promptly(self, word):
        began = time.perf_counter()
        redact(self._run(word, 8000))
        assert time.perf_counter() - began < 0.5

    def test_long_secret_name_word_run_returns_promptly(self):
        began = time.perf_counter()
        redact(self._run("KEY", 24000))
        assert time.perf_counter() - began < 0.5

    def test_lookaheads_leave_every_answer_equal(self):
        # the possessive lookaheads prune, they do not reinterpret: the
        # answers agree with the landed forms on flagged and named values
        assert redact("--password=hunter2") == "--password=<redacted>"
        assert redact("--api-token=" + "-".join(["v1", "v2"])) == "--api-token=<redacted>"
        assert redact("API_KEY=" + "-".join(["v1", "v2"])) == "API_KEY=<redacted>"
        assert redact("--token " + "-".join(["v1", "v2"])) == "--token <redacted>"

    def test_flag_eq_forms_only_the_flag_rule_masks(self):
        # co-final-product-120-C1-3: these forms are invisible to
        # SECRET_NAME_RE (the name run takes no dash) and are masked by the
        # flag rule alone, whose lookahead must keep its '=' terminator
        assert redact("--password-file=" + "-".join(["v1", "v2"])) == "--password-file=<redacted>"
        assert redact("--token-path=" + "-".join(["v1", "v2"])) == "--token-path=<redacted>"
        assert redact("-secret-x=" + "-".join(["v1", "v2"])) == "-secret-x=<redacted>"

    @pytest.mark.parametrize("size", [8000, 20000])
    def test_blank_run_after_a_header_value_returns_promptly(self, size):
        # co-final-product-120-C1-2: the header rule's own shape — its value
        # runs and the blank run behind it — must not walk the blank run at
        # every position. Measured on the round's tree: 0.003 s at 20,000.
        began = time.perf_counter()
        redact("Authorization: x" + " " * size + "y")
        assert time.perf_counter() - began < 0.5

    @pytest.mark.parametrize("size", [8000, 20000])
    def test_user_flag_run_returns_promptly(self, size):
        # every '-u' pair is a fresh start for AUTH_USER_RE; the stage's
        # skip-guard keeps the composite linear. Measured: 0.008 s at 20,000.
        began = time.perf_counter()
        redact("-u" * size)
        assert time.perf_counter() - began < 0.5

    @pytest.mark.parametrize("size", [8000, 20000])
    def test_space_flag_run_returns_promptly(self, size):
        # a run of FLAG_SPACE_SECRET_RE's own characters: dashes and name
        # words, never a blank. Measured: 0.029 s at 20,000.
        began = time.perf_counter()
        redact("--token-" * size)
        assert time.perf_counter() - began < 0.5

    @pytest.mark.parametrize("size", [8000, 20000, 40000])
    def test_many_headers_on_one_line_returns_promptly(self, size):
        # co-final-product-120-C1-2 (Z3): what each line asks of the header
        # pass — its start, its end, its end without trailing blanks and the
        # quotes before a name — is computed once per line, not once a
        # header. Measured 2026-12-07: 0.05 s at 40,000.
        began = time.perf_counter()
        redact("Cookie: x " * (size // 10))
        assert time.perf_counter() - began < 0.5

    @pytest.mark.parametrize("size", [8000, 20000, 40000])
    def test_many_headers_before_a_blank_run_returns_promptly(self, size):
        # the trailing blanks of a line are trimmed once, not once a header.
        # Measured 2026-12-07: 0.05 s at 40,000.
        began = time.perf_counter()
        redact("Cookie: x " * (size // 20) + " " * (size // 2))
        assert time.perf_counter() - began < 0.5

    @pytest.mark.parametrize("size", [8000, 20000, 40000])
    def test_colon_then_user_run_returns_promptly(self, size):
        # the user rule's scan walks a '-u' run once when a colon stands
        # before it. Measured 2026-12-07: 0.01 s at 40,000.
        began = time.perf_counter()
        redact(":" + "-u" * (size // 2))
        assert time.perf_counter() - began < 0.5

    @pytest.mark.parametrize("size", [8000, 20000, 40000])
    def test_blank_then_token_dash_run_returns_promptly(self, size):
        # the blank flag rule's scan walks a '--token-' run once when a
        # blank stands before it. Measured 2026-12-07: 0.02 s at 40,000.
        began = time.perf_counter()
        redact(" " + "--token-" * (size // 8))
        assert time.perf_counter() - began < 0.5

    @staticmethod
    def _best_of_three(body: str) -> float:
        best = None
        for _ in range(3):
            began = time.perf_counter()
            redact(body)
            taken = time.perf_counter() - began
            best = taken if best is None or taken < best else best
        return best

    def test_generated_timing_grid(self):
        # (Z3): every guarded stage's prefix by each class its quantifiers
        # admit by the stage's guard character before the run, behind it and
        # absent, at 8,000, 20,000 and 40,000 characters — the blank-running
        # classes of the user and flag-space rules included ('-u ' and
        # '--password ' runs behind a colon and before one). Each case under
        # 0.5 s and t(40,000) under three times t(20,000), each time the
        # best of three runs, no sleep; the ratio is judged only where
        # t(20,000) is large enough to be read (over 0.02 s). Measured
        # 2026-12-07: the whole grid answers in a few seconds, the slowest
        # case 0.06 s at 40,000.
        shapes = {
            "flag-space": ("--password", "w-", " "),
            "flag-eq": ("--token", "w-", "="),
            "user": ("-u", "u", ":"),
            "name": ("KEY", "K", "="),
            "user-space": ("", "-u ", ":"),
            "flag-space-blank": ("", "--password ", ":"),
        }
        for name, (prefix, filler, guard) in shapes.items():
            for placement in ("before", "behind", "absent"):
                times = {}
                for size in (8000, 20000, 40000):
                    run = filler * (size // len(filler) + 1)
                    if placement == "before":
                        body = prefix + guard + run
                    elif placement == "behind":
                        body = prefix + run + guard
                    else:
                        body = prefix + run
                    times[size] = (
                        self._best_of_three(body) if size > 8000 else self._best_of_three(body)
                    )
                assert times[20000] < 0.5, (name, placement, times)
                assert times[40000] < 0.5, (name, placement, times)
                if times[20000] > 0.02:
                    assert times[40000] < 3 * times[20000], (name, placement, times)

    def test_generated_header_timing_grid(self):
        # (Z3): the header stage's own prefix, many times on one line, in an
        # unclosed, a closed and an earlier-closed double- and
        # single-quoted argument, and before trailing blanks — each case
        # under 0.5 s with the same ratio bound and best-of-three runs.
        # Measured 2026-12-07 on the r3 tree: the twenty-one kinds answer
        # in 2.6 s together; before the once-per-end trim the quoted
        # then-blanks kinds measured 0.54 s at 20,000 (the failure the
        # kinds were written for).
        #
        # co-final-product-120-C1-2 (X2): the quoted kinds of the r2 report's
        # cost table join the grid — an unclosed and a closed double- and
        # single-quoted argument of many headers, each followed by a run of
        # trailing blanks, of tabs and of blank-and-carriage-return pairs
        # (the run before the closing quote when closed), and many empty
        # headers before a blank run — the shapes that walked the trim once
        # a header.
        prefix = "Cookie: x "

        def body(kind: str, size: int) -> str:
            run = prefix * (size // len(prefix))
            half = prefix * (size // 20)  # many headers over half the size
            if kind == "one-line":
                return run
            if kind == "unclosed-dq":
                return '"' + run
            if kind == "closed-dq":
                return '"' + run + '" url'
            if kind == "earlier-dq":
                return '"Cookie: a" ' + run
            if kind == "unclosed-sq":
                return "'" + run
            if kind == "closed-sq":
                return "'" + run + "' url"
            if kind == "earlier-sq":
                return "'Cookie: a' " + run
            if kind == "unclosed-dq-then-blanks":
                return '"' + half + " " * (size // 2)
            if kind == "closed-dq-blanks-url":
                return '"' + half + " " * (size // 2) + '" url'
            if kind == "unclosed-sq-then-blanks":
                return "'" + half + " " * (size // 2)
            if kind == "closed-sq-blanks-url":
                return "'" + half + " " * (size // 2) + "' url"
            if kind == "unclosed-dq-then-tabs":
                return '"' + half + "\t" * (size // 2)
            if kind == "closed-dq-tabs-url":
                return '"' + half + "\t" * (size // 2) + '" url'
            if kind == "unclosed-sq-then-tabs":
                return "'" + half + "\t" * (size // 2)
            if kind == "closed-sq-tabs-url":
                return "'" + half + "\t" * (size // 2) + "' url"
            if kind == "unclosed-dq-then-blank-cr":
                return '"' + half + " \r" * (size // 4)
            if kind == "closed-dq-blank-cr-url":
                return '"' + half + " \r" * (size // 4) + '" url'
            if kind == "unclosed-sq-then-blank-cr":
                return "'" + half + " \r" * (size // 4)
            if kind == "closed-sq-blank-cr-url":
                return "'" + half + " \r" * (size // 4) + "' url"
            if kind == "empty-headers-then-blanks":
                return '"' + "Cookie: " * (size // 16) + " " * (size // 2)
            return run + " " * (size // 2)  # trailing-blanks

        for kind in (
            "one-line",
            "unclosed-dq",
            "closed-dq",
            "earlier-dq",
            "unclosed-sq",
            "closed-sq",
            "earlier-sq",
            "unclosed-dq-then-blanks",
            "closed-dq-blanks-url",
            "unclosed-sq-then-blanks",
            "closed-sq-blanks-url",
            "unclosed-dq-then-tabs",
            "closed-dq-tabs-url",
            "unclosed-sq-then-tabs",
            "closed-sq-tabs-url",
            "unclosed-dq-then-blank-cr",
            "closed-dq-blank-cr-url",
            "unclosed-sq-then-blank-cr",
            "closed-sq-blank-cr-url",
            "empty-headers-then-blanks",
            "trailing-blanks",
        ):
            times = {
                size: self._best_of_three(body(kind, size)) for size in (8000, 20000, 40000)
            }
            assert times[20000] < 0.5, (kind, times)
            assert times[40000] < 0.5, (kind, times)
            if times[20000] > 0.02:
                assert times[40000] < 3 * times[20000], (kind, times)

    @pytest.mark.parametrize("word", ["--password", "-token"])
    def test_flag_run_behind_an_assignment_returns_promptly(self, word):
        # an '=' early in the line keeps the flag stage's skip-guard open
        # while the run behind it carries none: the possessive lookahead
        # then prunes every start cheaply. Measured on 2026-12-06: with the
        # lookahead 0.04 s; without it the rule's name stars backtrack at
        # every start and the same input runs 15-18 s.
        began = time.perf_counter()
        redact("x=" + "v" + " " + self._run(word, 8000))
        assert time.perf_counter() - began < 0.5


class TestHeaderValueKeepsTheBaseFloor:
    """co-final-product-120-C1-1: the base's own redactor is a floor — no
    character it masked may show again. Every credential-shaped string here
    is built from parts, never written whole."""

    def test_quoted_value_with_a_newline_is_whole(self):
        # the base's quoted alternative reaches past a newline and the new
        # rule must not give those characters back (part 1)
        for quote in ('"', "'"):
            text = "Authorization: " + quote + "abc" + chr(10) + "def" + quote
            assert redact(text) == "Authorization: <redacted>"

    def test_other_quote_inside_a_quoted_value(self):
        # the base's quoted alternative takes a value that begins with a
        # quote whole, other quotes and blanks inside it included (part 2)
        assert redact("Authorization: " + '"' + "a" + "'" + ' b"') == "Authorization: <redacted>"

    def test_other_quote_inside_a_quoted_value_across_a_newline(self):
        text = "Authorization: " + '"' + "a'" + chr(10) + 'b"'
        assert redact(text) == "Authorization: <redacted>"

    def test_trailing_blank_inside_the_quotes_is_masked(self):
        # the base masks the blank the closing quote holds in (part 3)
        text = "Authorization: " + '"' + "abc" + chr(32) + '"'
        assert redact(text) == "Authorization: <redacted>"

    def test_word_behind_a_colon_newline_is_masked(self):
        # the base's \s* behind the colon reaches the next line's first
        # word; the floor keeps that word masked (part 4)
        text = "X-Api-Key: a Cookie:" + chr(10) + "secret" + "word"
        out = redact(text)
        assert "secret" + "word" not in out

    def test_base_floor_differential(self):
        # The test calls redact itself against a frozen copy of the base's
        # redact (422fda17), built below from the base's pattern texts, over
        # a corpus built from parts — on 2026-12-07 some 1,429 lines. For
        # every input: every character the frozen base masks is masked, and
        # the answer redact returns shows exactly the spans the tree claims
        # — computed here, not through the tree's own rebuild, so the spans
        # are bound to the answer (co-final-product-120-C2-1, Z2). Rows of
        # the table of breaks replace the _redact_spans call — the tree's
        # own answer — by a stage copy, or drop spans from the tree's
        # rebuild; the Bearer-anchor corpus rows then turn the canary red.
        from vsdd.events import _header_extra_spans, _redact_spans, _token_spans
        checked = 0
        for line in _differential():
            base_out, base_proj = _base_redact_covered(line)
            assert base_out == _base_redact(line), line
            out, spans = _redact_spans(line)
            if _header_extra_spans(line) or _token_spans(line):
                # a line the header's value pass or the token pass over the
                # text as given reaches: the answer is bound to the spans the
                # tree claims — the token pass masks wider than the base on a
                # line with no header extra, by the ruling
                # co-final-product-419-C1-5 rests on, and the floor is held
                # by the covered-characters check behind this branch.
                assert redact(line) == out == _marked(line, spans), line
            else:
                assert redact(line) == out == _base_redact(line), line
            tree_cover = set()
            for start, end in spans:
                tree_cover.update(range(start, end))
            base_cover = set()
            for atom in base_proj:
                if isinstance(atom, tuple):
                    base_cover.update(atom)
            missing = base_cover - tree_cover
            assert not missing, (line, sorted(missing)[:5])
            checked += 1
        assert checked > 1000


class TestNoteAddHoldsTheBaseFloor:
    """(Z7): the note's check stands with no line of state/notes.py
    changed. A text the frozen base's redact changes is refused with the
    code ``secret`` — one of each kind of the differential's corpus — and a
    header with white space alone behind its colon is taken."""

    @staticmethod
    def _add(tmp_path, text):
        from vsdd.state.notes import note_add

        return note_add(tmp_path, text)

    def test_texts_the_base_changes_are_refused_as_secret(self, tmp_path):
        from vsdd.state.store import StoreRefused

        cred = "-".join(["bX9", "kQ4", "vAl", "ue7"])
        # (Z2)'s kinds, built from parts: a flag and its value parted by
        # each \s character other than a blank, a tab and a line feed, in a
        # text with no blank, tab or line feed ...
        texts = ["--password" + sep + cred for sep in _SEPS_NO_BLANK]
        # ... and a token of sixteen or more characters on the line after a
        # secret-bearing header whose line ends in the word Bearer
        texts.append("Authorization: x Bearer\n" + "t" + "o9" * 12)
        for text in texts:
            assert _base_redact(text) != text, text
            with pytest.raises(StoreRefused) as refused:
                self._add(tmp_path, text)
            assert refused.value.code == "secret", text

    def test_white_space_alone_behind_a_colon_is_taken(self, tmp_path):
        text = "see the authorization:\xa0"
        assert _base_redact(text) == text
        stored = self._add(tmp_path, text)
        assert stored["text"] == text


def _flatten(atoms):
    for atom in atoms:
        if isinstance(atom, int):
            yield atom
        else:
            yield from _flatten(atom)


def _marked(text: str, spans) -> str:
    """The text with exactly the claimed spans masked, each maximal run one
    marker — computed here, not by the tree's own rebuild, so the spans the
    tree returns are bound to the answer redact gives
    (co-final-product-120-C2-1)."""
    merged: list[list[int]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1][1] = end
        else:
            merged.append([start, end])
    out: list[str] = []
    pos = 0
    for start, end in merged:
        out.append(text[pos:start])
        out.append("<redacted>")
        pos = end
    out.append(text[pos:])
    return "".join(out)


def _value_span(match, rule):
    """The span of the part a stage's replacement turns into the marker: the
    value group where the rule keeps its name group, the whole match where
    the rule has no group of its own (the token rules)."""
    if rule == "value":
        return match.span(2)
    if rule == "tail":
        return match.end(1), match.end()
    return match.span()


def _apply_stage(current, proj, pattern, rule):
    """One redaction stage over `current`: every match becomes the marker,
    and the projection answers, for every output character, the original
    indices it represents — a marker carries the original indices it covered."""
    out, out_proj, pos = [], [], 0
    for match in pattern.finditer(current):
        if match.end() == match.start():
            continue
        out.append(current[pos:match.start()])
        out_proj.extend(proj[pos:match.start()])
        gs, ge = _value_span(match, rule)
        covered = tuple(sorted(set(_flatten(proj[gs:ge]))))
        out.append("<redacted>")
        out_proj.extend([covered] * len("<redacted>"))
        pos = match.end()
    out.append(current[pos:])
    out_proj.extend(proj[pos:])
    return "".join(out), out_proj


def _closing_quote(text: str, value_start: int, limit: int, opener: str) -> int:
    """The quote that closes the argument the header stands in, read as the
    shell reads a word (co-final-product-120-C1-5): a backslash-escaped
    character inside a double-quoted argument is skipped, so an escaped
    double quote does not close it, and the shell's ``'\\''`` idiom inside a
    single-quoted argument is stepped over. ``-1`` when no closing quote
    stands behind the value."""
    if opener == '"':
        i = value_start
        while i < limit:
            c = text[i]
            if c == "\\":
                i += 2
                continue
            if c == '"':
                return i
            i += 1
        return -1
    i = value_start
    idiom = "'\\''"
    while i < limit:
        if text.startswith(idiom, i):
            i += 4
            continue
        if text[i] == "'":
            return i
        i += 1
    return -1


def _header_tree_stage(current, proj):
    """The tree's header stage, driven by events.py's own helpers: the union
    of the floor's one-word span and the value-to-the-end span."""
    spans = []
    for match in _HEADER_FLOOR_RE.finditer(current):
        spans.append((match.start(2), match.end(2)))
    for match in _HEADER_PREFIX_RE.finditer(current):
        line_end = current.find(chr(10), match.end())
        if line_end == -1:
            line_end = len(current)
        line_start = current.rfind(chr(10), 0, match.start()) + 1
        # the opener rule the product once kept in _opening_quote: the last
        # quotation mark on the header's own line before the header's name
        double = current.rfind('"', line_start, match.start())
        single = current.rfind("'", line_start, match.start())
        opener = ('"' if double != -1 else "") if double >= single else "'"
        closer = _closing_quote(current, match.end(), line_end, opener) if opener else -1
        end = closer if closer != -1 else line_end
        trimmed = end
        while trimmed > match.end() and current[trimmed - 1] in " \t\r":
            trimmed -= 1
        span = _header_value_span(current, match.end(), trimmed)
        if span:
            spans.append(span)
    if not spans:
        return current, proj
    spans.sort()
    merged = [list(spans[0])]
    for start, end in spans[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    out, out_proj, pos = [], [], 0
    for start, end in merged:
        out.append(current[pos:start])
        out_proj.extend(proj[pos:start])
        covered = tuple(sorted(set(_flatten(proj[start:end]))))
        out.append("<redacted>")
        out_proj.extend([covered] * len("<redacted>"))
        pos = end
    out.append(current[pos:])
    out_proj.extend(proj[pos:])
    return "".join(out), out_proj


_OTHER_STAGES = (
    (SECRET_NAME_RE, "value"),
    (FLAG_SPACE_SECRET_RE, "tail"),
    (FLAG_EQ_SECRET_RE, "tail"),
    (AUTH_USER_RE, "value"),
)


def _pipeline(text, header):
    proj = list(range(len(text)))
    current = text
    for pattern, rule in _OTHER_STAGES:
        current, proj = _apply_stage(current, proj, pattern, rule)
    if header == "tree":
        current, proj = _header_tree_stage(current, proj)
    else:
        # the base's own header rule: the value behind the colon is one
        # quoted string or one run of non-space characters
        current, proj = _apply_stage(current, proj, _HEADER_FLOOR_RE, "value")
    for token in TOKEN_PATTERNS:
        current, proj = _apply_stage(current, proj, token, "all")
    return current, proj


def _differential():
    """The differential's corpus, built from parts: every input the landed
    masking tests hand to redact, a grid of header, flag, name=value, -u and
    token shapes bare, quoted singly and doubly, at a line's start and end,
    one and two on a line, the white-space separators the base's rules take
    and the Bearer-anchor rows (co-final-product-120-C2-1)."""
    cred = "-".join(["bX9", "kQ4", "vAl", "ue7"])
    nl, cr, blank, tab = chr(10), chr(13), chr(32), chr(9)
    names = ["Authorization", "X-Api-Key", "Cookie", "x-auth-token"]
    wrappers = ["%s", "-H '%s'", '-H "%s"', "echo %s"]
    values = [
        "Basic " + cred,
        "Bearer " + cred,
        cred,
        '"' + "abc" + blank + '"',
        '"' + "a" + nl + "b" + '"',
        "a=b; c=d",
        "",
        blank,
    ]
    tails = ["", " https://api.example.test/x", cr, cr + nl + "GET /x"]
    lines, seen = [], set()

    def add(line):
        if line not in seen:
            seen.add(line)
            lines.append(line)

    for name in names:
        for pad in ("", blank):
            for wrapper in wrappers:
                for value in values:
                    for tail in tails:
                        add(wrapper % (name + ":" + pad + value) + tail)
    flag_shapes = [
        "--password=" + cred,
        "--token " + cred,
        "--password-file=" + cred,
        "-secret-x=" + cred,
        "GH_TOKEN=" + cred,
        "KEY=" + cred,
        "-u " + "u" + "7" + ":p" + "8",
        "ghp_" + "a" * 24,
        "AKIA" + "2" * 16,
        "--token-" * 40,
        "-u" * 60,
        "KEY" * 60,
    ]
    for shape in flag_shapes:
        for wrapper in ("%s", "-H '%s'"):
            add(wrapper % shape)
    for name in ("Authorization", "Cookie"):
        add(name + ": Bearer " + cred + nl + "--password=" + cred)
        add("curl -sS -H " + '"' + name + ": Bearer " + cred + '" https://example.test')

    # co-final-product-120-C2-1 (Z2): every \s character other than a blank,
    # a tab and a line feed as the separator of a flag and its value, in a
    # text with no blank, tab or line feed
    for sep in _SEPS_NO_BLANK:
        assert not (" " in sep or "\t" in sep or nl in sep)
        add("--password" + sep + cred)
        add("--token-x" + sep + cred)
        add('--secret' + sep + '"' + "a" + sep + "b" + '"')
        add("see the authorization:" + sep)
        add("Cookie:" + sep)
        add("Authorization:" + sep + "a" + sep + "b")
        add("-u" + sep + "u7:p8")
    # (Z2): Bearer as the last word of a header's line and a token of sixteen
    # or more characters behind a blank, a line feed, a blank and a line
    # feed, and a carriage return and a line feed
    tok = "t" + "o9" * 12
    for tail in (" ", nl, " " + nl, cr + nl, "  ", tab + nl):
        add("Authorization: x Bearer" + tail + tok)
        add("Cookie: Bearer" + tail + tok)
        add("X-Api-Key: Bearer " + tail + tok)
        add("x-auth-token: Bearer" + tail + tok + " tail")
    # the first confirmer's four parts of co-final-product-120-C1-1
    add("X-Api-Key: a Cookie:" + nl + "secret" + "word")
    # the shell-word reader's two cases (C1-5 part 4 (a), Z4)
    add('curl -H "Authorization: Bearer ' + cred + '\\"' + cred + '" url')
    add("curl -H 'Authorization: Bearer " + cred + "'\\''" + cred + "' url")
    add("curl -H 'Authorization: " + cred + "'\\''" + cred + "'\\''" + cred + "' url")
    add("echo 'Authorization: " + cred + "'\\''")
    # the report grid's kinds d120.py's build() generates that the landed
    # shapes did not carry (co-final-product-120-C2-1, Z2): a header inside
    # a JSON object's string, a heredoc, continuations, the next header on
    # the next line, a token before and behind a header, and every \s
    # character behind the colon, inside the value and behind -u
    body = "0123456789abcdefghij"
    toks = [
        "gh" + "p_" + body,
        "github" + "_pat_" + body,
        "gh" + "o_" + body,
        "AK" + "IA" + "0123456789ABCDEF",
        "s" + "k-" + body,
        "xo" + "xb-" + body,
    ]
    url = "https://host.example/p/q?x=1"
    pw = "-".join(["u7", "p8", "u9"])
    for h in ("Authorization", "Cookie", "X-Api-Key"):
        for scheme in ("Basic ", "Bearer "):
            add('{"hdr": "' + h + ": " + scheme + cred + '", "other": "keep-me", "n": 1}')
            add("cat <<EOF\n" + h + ": " + scheme + cred + "\nEOF\necho after")
            add("curl -H '" + h + ": " + scheme + cred + "' \\\n  " + url)
            add(h + ": " + scheme + "\\\n" + cred)
            add("curl -H \\\n'" + h + ": " + scheme + cred + "' " + url)
            add("X-Api-Key: " + cred + " " + h + ":\n" + cred)
            add("--password " + cred + " " + h + ": " + scheme + cred)
            add(h + ": " + scheme + cred + " --password " + cred)
            add("curl -u user:" + pw + " " + h + ": " + scheme + cred + " " + url)
        for tok in toks:
            add(h + ": x " + tok)
            add(tok + " " + h + ": Basic " + cred)
    for w in _SEPS_ALL:
        add("Authorization:" + w + "Basic " + cred)
        add("see the Authorization:" + w)
        add("Authorization: Basic " + cred + w + cred)
        add("curl -u" + w + "user:" + pw + " " + url)
        add("Authorization: Bearer" + w + "t" + "o9" * 12)
    for line in lines:
        yield line


# The base's own patterns (422fda17), frozen: the possessive forms the tree
# carries are proven to leave every answer equal (co-final-product-99-C2-2),
# so the frozen copy is built from the base's pattern texts.
_BASE_SECRET_VALUE = r"(?:\"[^\"]*\"|\'[^\']*\'|\S+)"
_BASE_RULES = (
    (
        re.compile(
            r"(?i)\b([A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTHORIZATION|COOKIE)[A-Z0-9_]*)=("
            + _BASE_SECRET_VALUE
            + ")"
        ),
        lambda m: m.group(1) + "=<redacted>",
        "value",
    ),
    (
        re.compile(r"(?i)(--(?:password|token|secret|api-key)[-\w]*\s+)" + _BASE_SECRET_VALUE),
        lambda m: m.group(1) + "<redacted>",
        "tail",
    ),
    (
        re.compile(r"(?i)(--?[-\w]*(?:password|token|secret)[-\w]*=)" + _BASE_SECRET_VALUE),
        lambda m: m.group(1) + "<redacted>",
        "tail",
    ),
    (
        re.compile(r"(?i)(-u\s*[^\s:@/]+:)(\S+)"),
        lambda m: m.group(1) + "<redacted>",
        "value",
    ),
    (
        re.compile(
            r"(?i)((?:x-)?(?:api-key|authorization|cookie|auth-token)\s*:\s*)"
            + _BASE_SECRET_VALUE
        ),
        lambda m: m.group(1) + "<redacted>",
        "tail",
    ),
)


def _base_redact(text: str) -> str:
    """422fda17's redact, frozen: its five stages unguarded, in its order,
    then the token patterns (co-final-product-120-C2-1)."""
    cur = text
    for pattern, repl, _ in _BASE_RULES:
        cur = pattern.sub(repl, cur)
    for token in TOKEN_PATTERNS:
        cur = token.sub("<redacted>", cur)
    return cur


def _base_stage(cur, proj, pattern, rule):
    """One frozen stage: the value span becomes the marker, the kept group
    text around it stays, and the projection carries the original indices."""
    out, out_proj, pos = [], [], 0
    for match in pattern.finditer(cur):
        gs, ge = _value_span(match, rule)
        if ge == gs:
            continue
        out.append(cur[pos:gs])
        out_proj.extend(proj[pos:gs])
        covered = tuple(sorted(set(_flatten(proj[gs:ge]))))
        out.append("<redacted>")
        out_proj.extend([covered] * len("<redacted>"))
        pos = ge
    out.append(cur[pos:])
    out_proj.extend(proj[pos:])
    return "".join(out), out_proj


def _base_redact_covered(text: str):
    """The projection twin of :func:`_base_redact`: the same stages, with
    the original indices each replacement erased. Asserted equal to the
    frozen answer on every corpus line."""
    proj = list(range(len(text)))
    cur = text
    for pattern, _, rule in _BASE_RULES:
        cur, proj = _base_stage(cur, proj, pattern, rule)
    for token in TOKEN_PATTERNS:
        cur, proj = _base_stage(cur, proj, token, "all")
    return cur, proj


class TestHeaderArgumentEnds:
    """co-final-product-120-C1-5: the argument's own quote ends the value,
    the line's carriage return and the closing quote stay visible, the
    blanks behind the colon do not cross the newline and mask nothing when
    the value is empty."""

    def test_blank_after_a_word_quote_does_not_end_the_value(self):
        cred = "-".join(["bX9", "kQ4", "vAl", "ue7"])
        line = "-H 'Authorization: Bearer \"" + cred + "\" more' url"
        assert redact(line) == "-H 'Authorization: <redacted>' url"

    def test_carriage_return_stays_outside_the_mask(self):
        text = "Authorization: Bearer cR3" + chr(13) + chr(10) + "GET /"
        assert redact(text) == "Authorization: <redacted>" + chr(13) + chr(10) + "GET /"

    def test_blanks_behind_the_colon_do_not_cross_the_newline(self):
        text = "Authorization:" + chr(10) + "GET /x"
        assert redact(text) == "Authorization:" + chr(10) + "<redacted> /x"

    def test_only_blanks_behind_the_colon_masks_nothing(self):
        # the state store refuses a note redact would change; the base took
        # this note, so the tree must take it too
        text = "see the authorization:  "
        assert redact(text) == text

    def test_closing_quote_stays_visible(self):
        cred = "-".join(["bX9", "kQ4", "vAl", "ue7"])
        line = 'curl -sS -H "Authorization: Bearer ' + cred + '" https://api.example.test/x'
        assert (
            redact(line)
            == 'curl -sS -H "Authorization: <redacted>" https://api.example.test/x'
        )

    def test_escaped_double_quote_does_not_end_the_value(self):
        # co-final-product-120-C1-5 part 4 (a), way (a) of the ruling (Z4):
        # a backslash-escaped double quote inside a double-quoted argument
        # does not close it — the second half of the value is masked and the
        # argument's own closing quote stands
        cred = "-".join(["bX9", "kQ4", "vAl", "ue7"])
        line = 'curl -H "Authorization: Bearer ' + cred + '\\"' + cred + '" url'
        assert redact(line) == 'curl -H "Authorization: <redacted>" url'

    def test_single_quote_idiom_does_not_end_the_value(self):
        # way (a): the shell's '\'' idiom inside a single-quoted argument is
        # stepped over, so the value runs to the argument's own closing
        # quote and the url behind it stands
        cred = "-".join(["bX9", "kQ4", "vAl", "ue7"])
        line = "curl -H 'Authorization: Bearer " + cred + "'\\''" + cred + "' url"
        assert redact(line) == "curl -H 'Authorization: <redacted>' url"

    def test_single_quote_idiom_twice_and_at_the_value_s_end(self):
        cred = "-".join(["bX9", "kQ4", "vAl", "ue7"])
        twice = "curl -H 'Authorization: " + cred + "'\\''" + cred + "'\\''" + cred + "' url"
        assert redact(twice) == "curl -H 'Authorization: <redacted> url"
        at_end = "echo 'Authorization: " + cred + "'\\''"
        assert redact(at_end) == "echo 'Authorization: <redacted>"

    @pytest.mark.parametrize("between", ["", " ", "\t"], ids=["none", "blank", "tab"])
    @pytest.mark.parametrize("quote", ['"', "'"])
    def test_closing_quote_directly_behind_the_colon_url_stands(self, quote, between):
        # co-final-product-120-r2-C2-2: a closing quote standing directly
        # behind the colon — nothing, a blank or a tab between — is found by
        # the closer's lookup, the argument ends there and the url behind it
        # stands: redact answers exactly the frozen base's answer. Every
        # shaped value here is built from parts; no credential is written.
        url = "https://" + "ho" + "st.exam" + ".pl" + "/p?q=1"
        line = "curl -H " + quote + "Authorization:" + between + quote + " " + url
        out = redact(line)
        assert out == _base_redact(line), (line, out)
        assert url in out, (line, out)

    @pytest.mark.parametrize(
        "sep", [chr(11), chr(12), "\xa0", "\u2003", chr(28), chr(30), "\x85", "\u2028"]
    )
    def test_white_space_alone_behind_the_colon_masks_nothing(self, sep):
        # part 4 of the finding, ruled (Z4): emptiness is judged with the
        # base's class — a value of white space alone, any \s, masks
        # nothing, so vsdd note takes what the base took
        text = "see the authorization:" + sep
        assert redact(text) == text
        text = "Authorization:" + sep
        assert redact(text) == text

    @pytest.mark.parametrize("tail", [" ", "\t", " \t", " " + chr(10), "\t" + chr(10)])
    def test_trailing_blanks_and_tabs_stay_outside_the_mask(self, tail):
        # co-final-product-120-C2-2, ruled (Z5): the trim keeps a header
        # line's trailing blanks and tabs outside the mask, bare and before
        # a line feed
        text = "Authorization: Bearer cR3" + tail
        assert redact(text) == "Authorization: <redacted>" + tail

    @pytest.mark.parametrize("tail", [" ", "\t"])
    def test_quoted_value_trailing_blank_stays_outside_the_mask(self, tail):
        # co-final-product-120-C2-2: the shared per-end trim of
        # _header_extra_spans — read once for each distinct end of a line
        # and reused by every header that ends there — keeps the blanks and
        # tabs before a quoted value's closing quote outside the mask, and
        # the unclosed quoted argument's trailing blank and tab stay
        # outside it bare and before a line feed
        cred = "-".join(["bX9", "kQ4", "vAl", "ue7"])
        closed = 'curl -H "Authorization: Bearer ' + cred + tail + '" url'
        assert redact(closed) == 'curl -H "Authorization: <redacted>' + tail + '" url'
        bare = "'Authorization: Bearer " + cred + tail
        assert redact(bare) == "'Authorization: <redacted>" + tail
        before_lf = bare + chr(10) + "next"
        assert (
            redact(before_lf) == "'Authorization: <redacted>" + tail + chr(10) + "next"
        )

    @pytest.mark.parametrize("sep", _SEPS_NO_BLANK)
    def test_white_space_alone_in_a_quoted_argument_masks_nothing(self, sep, tmp_path):
        # co-final-product-120-r2-C1-4: the quoted path's emptiness branch —
        # a value of white space alone behind the colon, inside an unclosed
        # single-quoted and an unclosed double-quoted argument, masks
        # nothing and is taken by the note's check
        for mark in ("'", '"'):
            bare = "echo " + mark + "Authorization:" + sep
            assert redact(bare) == bare, (mark, sep)
            assert _base_redact(bare) == bare, (mark, sep)
            stored = self._note_add(tmp_path, bare)
            assert stored["text"] == bare, (mark, sep)
        # the closed argument: the tree answers the base's answer
        closed = "curl -H 'Authorization:" + chr(11) + "' url"
        assert redact(closed) == _base_redact(closed), closed

    def test_two_headers_on_one_line_each_masked_to_its_own_end(self):
        # co-final-product-120-r3-C1-1: the trim's memo is keyed by the end
        # each header's value runs to — a trimmed end is reused only by the
        # headers that share that end. Two secret-bearing headers on one
        # line, in four shapes: every atom of both values is masked, the
        # closing quotes and the url stand and the trailing blanks stay
        # outside the mask. Every credential-shaped value is built from
        # parts; none is written whole.
        first = "-".join(["bX9", "kQ4", "vAl", "ue7"])
        second = "-".join(["cY8", "mL3", "wZn", "uD2"])
        third = "-".join(["eZ7", "nQ5", "xR1", "vK4"])
        url = "https://" + "ho" + "st.exam" + ".pl" + "/p"

        # (i) two closed double-quoted arguments on one line, the second
        # value of two parts with a blank run before its close and a url
        # behind
        line = (
            'curl -H "Authorization: Bearer ' + first
            + '" -H "Cookie: n=' + second + "; m=" + third + "   " + '" ' + url
        )
        out = redact(line)
        closed = 'curl -H "Authorization: <redacted>" -H "Cookie: <redacted>   " '
        assert out == closed + url, (line, out)
        assert first not in out and second not in out and third not in out, out

        # (ii) the same in single quotes
        line = (
            "curl -H 'Authorization: Bearer " + first
            + "' -H 'Cookie: n=" + second + "; m=" + third + "   " + "' " + url
        )
        out = redact(line)
        closed = "curl -H 'Authorization: <redacted>' -H 'Cookie: <redacted>   ' "
        assert out == closed + url, (line, out)
        assert first not in out and second not in out and third not in out, out

        # (iii) a closed quoted argument, then an unquoted header running
        # to the line's end with trailing blanks
        line = (
            'curl -H "Authorization: Bearer ' + first
            + '" -H Cookie: n=' + second + "; m=" + third + "   "
        )
        out = redact(line)
        assert out == 'curl -H "Authorization: <redacted>" -H Cookie: <redacted>   ', (
            line,
            out,
        )
        assert first not in out and second not in out and third not in out, out

        # (iv) a first header with trailing blanks before its close, then a
        # second unclosed one
        line = (
            "curl -H 'Authorization: Bearer " + first
            + "\t' 'Cookie: n=" + second + "; m=" + third
        )
        out = redact(line)
        assert out == "curl -H 'Authorization: <redacted>\t' 'Cookie: <redacted>", (
            line,
            out,
        )
        assert first not in out and second not in out and third not in out, out

    @staticmethod
    def _note_add(tmp_path, text):
        from vsdd.state.notes import note_add

        return note_add(tmp_path, text)


class TestOnePassScansMatchTheirRules:
    """The one-pass walkers' answers are the rules' own, proved over a
    generated corpus (the promise at _HAS_SPACE_RE). co-final-product-120-C2-1,
    found by the seed-2107 differential: the flag rule's keyword is
    case-insensitive, and a plain find of the lower-case words read weaker
    than the rule — '-uPASSWORD=' left the value standing."""

    @staticmethod
    def _answer(text: str, cuts) -> str:
        out, pos = [], 0
        for start, end in cuts:
            out.append(text[pos:start])
            out.append("<redacted>")
            pos = end
        out.append(text[pos:])
        return "".join(out)

    # a made-up credential and a made-up token, built from parts
    CRED = "-".join(["bX9", "kQ4", "vAl", "ue7"])

    def test_flag_eq_keyword_case_matches_the_rule(self):
        # the reduced seed-2107 differential line: an upper-case keyword
        # behind a dash, a marker from the name stage before the value's
        # residue, and the residue's run reaching past a made-up credential
        text = (
            "q4K7mF5-zA" + "-uPASSWORD="
            + "'" + chr(92) + "'''q" + "Zx9" * 3 + chr(13) + chr(10)
        )
        base = FLAG_EQ_SECRET_RE.sub(lambda m: m.group(1) + "<redacted>", text)
        assert self._answer(text, _flag_eq_cuts(text)) == base
        assert _flag_eq_cuts(text), "the scan must cut where the rule matches"
        assert redact(text) == _base_redact(text)

    def test_user_candidate_ending_at_a_blank_retries(self):
        # the reduced seed-3407 differential line: a `-u` candidate whose
        # segment ends at a blank is failed, and a second `-u` ending exactly
        # at that blank begins its own blank run and reaches the url's colon
        # — the base masks the url's run, so the tree must too
        url = "https://" + "ho" + "st.exam.pl" + "/p?q=1"
        text = "-u -u   " + url + " " + url
        assert _auth_user_cuts(text), "the scan must cut where the rule matches"
        assert self._answer(text, _auth_user_cuts(text)) == (
            AUTH_USER_RE.sub(lambda m: m.group(1) + "<redacted>", text)
        )
        assert _base_redact(text) == redact(text)

    def test_scans_equal_their_rules_over_a_generated_corpus(self):
        import random

        rng = random.Random(1207)
        pieces = [
            "-", "--", "-u", "-U", "a", "z", "9", "P", "W", "D", "T", "O",
            "K", "N", "S", "E", "=", ":", "@", "/", " ", "\t", "\n", '"',
            "'", chr(92), "\xa0", ";", "password", "PASSWORD", "Token",
            "SECRET", "API-KEY", "api-key", self.CRED, "word", "\x0b", "\x0c",
            # the long basic-auth spellings and their tail, for ORCH-2267's
            # scan: the walker must answer the rule on every mixture of the
            # flag's own pieces
            "user", "ser", "proxy-user", "--user", "--proxy-user",
        ]
        rules = (
            (FLAG_SPACE_SECRET_RE, _flag_space_cuts),
            (FLAG_EQ_SECRET_RE, _flag_eq_cuts),
            (AUTH_USER_RE, _auth_user_cuts),
        )
        checked = 0
        for _ in range(4000):
            body = "".join(rng.choice(pieces) for _ in range(rng.randint(0, 10)))
            for pattern, scan in rules:
                if pattern is AUTH_USER_RE:
                    # the rule has two arms since ORCH-2267: the flag group
                    # differs by arm, so the substitution reads the arm's
                    # own group (the other rules keep their first group)
                    rule_answer = _auth_rule_sub(body)
                else:
                    rule_answer = pattern.sub(lambda m: m.group(1) + "<redacted>", body)
                scan_answer = self._answer(body, scan(body))
                assert scan_answer == rule_answer, (body, pattern.pattern)
                checked += 1
        assert checked > 10000

