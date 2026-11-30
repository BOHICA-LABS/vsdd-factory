"""The webcalls grammar (plan widen wave 2 rules-secrets.md 7, T17 and T18):
each function of ``vsdd.hooks.webcalls`` on each kind of input, corrupt text
included, and — S5 — a second checker written from the spec's sentence with
``urlsplit``, agreeing differentially with ``loopback_call`` over 2,000
generated calls (seed 0)."""

from __future__ import annotations

import random
import re
import urllib.parse
from pathlib import Path

from vsdd.hooks import webcalls as wc

PORTS = {28100, 28101, 28102}


def test_t17_addresses():
    """Words that begin with the scheme in any case, and --name=value
    values; anything else is skipped, corrupt input included."""
    assert wc.addresses(["http://a/x", "-sS", "https://B/y"]) == ("http://a/x", "https://B/y")
    assert wc.addresses(["HTTPS://c/z", "--url=http://d/w"]) == ("HTTPS://c/z", "http://d/w")
    assert wc.addresses(["--url=http://d/w", "x"]) == ("http://d/w",)
    assert wc.addresses([]) == ()
    assert wc.addresses(["ftp://e/", "http:", "notaurl"]) == ()
    assert wc.addresses([None, 5, ""]) == ()  # unexpected words are skipped
    assert wc.addresses([None]) == ()
    assert wc.addresses(["--url=", "--=http://f/"]) == ("http://f/",)


def test_t17_loopback_port():
    """The whole-text match of the loopback form; everything else None."""
    assert wc.loopback_port("http://127.0.0.1:28100/api") == 28100
    assert wc.loopback_port("https://localhost:1") == 1
    assert wc.loopback_port("http://[::1]:8123/x") == 8123
    assert wc.loopback_port("HTTP://LOCALHOST:80/") == 80
    assert wc.loopback_port("http://127.0.0.1:8123/@evil.com") is None
    assert wc.loopback_port("http://example.com:80/x") is None
    assert wc.loopback_port("http://127.0.0.1/x") is None
    assert wc.loopback_port("127.0.0.1:8123/x") is None
    assert wc.loopback_port("http://127.0.0.1:8123a/x") is None
    assert wc.loopback_port("") is None
    assert wc.loopback_port(None) is None
    assert wc.loopback_port(5) is None
    assert wc.loopback_port("http://127.0.0.1:8123/with space") is None


def test_t17_upload_flag():
    """curl's and wget's upload words, found by spelling alone
    (widen-rules-secrets-r4-C1-7 part 8, the fifth round): for curl a
    one-dash word that holds ``d``, ``F`` or ``T`` anywhere after the dash —
    so ``-4d`` and ``-Od`` are uploads, and the glued ``-XPOST`` and
    ``-oTmp`` became uploads with this round, whose earlier test called
    them none — and a long word whose name abbreviates one of the upload
    names; wget's abbreviations of ``--post-*``/``--body-*`` likewise, and
    wget's ``-T`` is still a timeout; other programs have none."""
    assert wc.upload_flag("curl", ["-sSd", "x", "http://a/"]) == "-sSd"
    assert wc.upload_flag("curl", ["-d@f", "http://a/"]) == "-d@f"
    assert wc.upload_flag("curl", ["-Gd", "k=x", "http://a/"]) == "-Gd"
    assert wc.upload_flag("curl", ["-qd", "x", "http://a/"]) == "-qd"
    assert wc.upload_flag("curl", ["--data", "x", "http://a/"]) == "--data"
    assert wc.upload_flag("curl", ["--data=x", "http://a/"]) == "--data=x"
    assert wc.upload_flag("curl", ["--json", "x", "http://a/"]) == "--json"
    assert wc.upload_flag("curl", ["-T", ".env", "https://a/"]) == "-T"
    assert wc.upload_flag("curl", ["-XPOST", "http://a/"]) == "-XPOST"
    assert wc.upload_flag("curl", ["-oTmp", "http://a/"]) == "-oTmp"
    assert wc.upload_flag("curl", ["-4d", "x=1", "http://a/"]) == "-4d"
    assert wc.upload_flag("curl", ["-Od", "x=1", "http://a/"]) == "-Od"
    assert wc.upload_flag("curl", ["--da", "x", "http://a/"]) == "--da"
    assert wc.upload_flag("curl", ["--data-b", "@f", "http://a/"]) == "--data-b"
    assert wc.upload_flag("curl", ["--upl", "f", "http://a/"]) == "--upl"
    assert wc.upload_flag("curl", ["--fo", "a=b", "http://a/"]) == "--fo"
    assert wc.upload_flag("curl", ["--js", "{}", "http://a/"]) == "--js"
    assert wc.upload_flag("curl", ["-sS", "http://a/"]) is None
    assert wc.upload_flag("curl", ["-fsSL", "http://a/"]) is None
    assert wc.upload_flag("wget", ["--post-data", "x", "http://a/"]) == "--post-data"
    assert wc.upload_flag("wget", ["--post-file", "f", "http://a/"]) == "--post-file"
    assert wc.upload_flag("wget", ["--body-data", "x", "http://a/"]) == "--body-data"
    assert wc.upload_flag("wget", ["--post-d=x", "http://a/"]) == "--post-d=x"
    assert wc.upload_flag("wget", ["--body-f=README.md", "http://a/"]) == (
        "--body-f=README.md"
    )
    assert wc.upload_flag("wget", ["-T", "10", "http://a/"]) is None
    assert wc.upload_flag("nc", ["-d", "x"]) is None
    assert wc.upload_flag("", ["-d"]) is None
    assert wc.upload_flag("curl", [None, 5, "--data"]) == "--data"


def test_t17_loopback_call_kinds():
    """The closed grammar: flags, valued options with separate or attached
    values, -o only with /dev/null, and every address loopback on a port of
    ``ports``. -L is no flag of the grammar (WR-rules-secrets-5), and
    ``--name=value`` holds only for a valued option."""
    good = ["-sS", "-X", "POST", "-H", "Content-Type: x", "--data", '{"a":1}',
            "--header=X: y", "http://127.0.0.1:28100/api"]
    assert wc.loopback_call("curl", good, PORTS) is True
    assert wc.loopback_call("/usr/bin/curl", good, PORTS) is True
    assert wc.loopback_call("curl", ["-o", "/dev/null", "http://127.0.0.1:28100/"],
                            PORTS) is True
    assert wc.loopback_call("curl", ["-N", "-d", "x", "http://127.0.0.1:28100/"],
                            PORTS) is False  # N is no letter of the grammar
    assert wc.loopback_call("curl", ["--max-time=5", "http://127.0.0.1:28100/"],
                            PORTS) is True
    assert wc.loopback_call("curl", ["-o/tmp/x", "http://127.0.0.1:28100/"],
                            PORTS) is False
    assert wc.loopback_call("curl", ["-o", "/tmp/x", "http://127.0.0.1:28100/"],
                            PORTS) is False
    assert wc.loopback_call("curl", ["-x", "http://127.0.0.1:28100/"], PORTS) is False
    # -L follows a 307/308 and may resend the body to any host: no flag
    assert wc.loopback_call("curl", ["-sSL", "-d", "x", "http://127.0.0.1:28100/"],
                            PORTS) is False
    assert wc.loopback_call("curl", ["-L", "http://127.0.0.1:28100/"],
                            PORTS) is False
    # --name=value only for a valued option: curl 8.5.0 refuses the rest
    assert wc.loopback_call("curl", ["--attached=y", "http://127.0.0.1:28100/"],
                            PORTS) is False
    assert wc.loopback_call("curl", ["--proxy=http://evil.example:8080",
                                     "http://127.0.0.1:28100/"], PORTS) is False
    assert wc.loopback_call("curl", ["--connect-to=a:b:1",
                                     "http://127.0.0.1:28100/"], PORTS) is False
    assert wc.loopback_call("curl", ["http://127.0.0.1:28100/api",
                                     "http://127.0.0.1:99999/b"], PORTS) is False
    assert wc.loopback_call("curl", ["http://127.0.0.1:28100/api",
                                     "junk"], PORTS) is False
    assert wc.loopback_call("curl", ["-sS"], PORTS) is False  # no address
    assert wc.loopback_call("curl", [], PORTS) is False
    assert wc.loopback_call("curl", ["--url", "http://127.0.0.1:28100/x"],
                            PORTS) is True
    assert wc.loopback_call("curl", ["--url=http://127.0.0.1:28100/x"],
                            PORTS) is True
    assert wc.loopback_call("curl", ["--url", "http://example.com/x"], PORTS) is False
    assert wc.loopback_call("wget", ["--post-data", "x", "http://127.0.0.1:28100/"],
                            PORTS) is False  # the grammar is curl's
    assert wc.loopback_call("nc", ["-d", "x"], PORTS) is False
    assert wc.loopback_call("curl", [None, 5], PORTS) is False
    # a fault is answered False, never raised
    assert wc.loopback_call(None, None, None) is False


def test_t18_differential_with_second_checker():
    """S5: over 2,000 generated calls (seed 0) the reader and a second
    checker written from plan 3.4's sentence with urlsplit agree — the
    second checker spells the grammar from the plan alone, never copying the
    code's letter sets (WR-rules-secrets-5)."""
    rng = random.Random(0)
    flags = ["-s", "-S", "-sS", "-vg", "--silent", "--show-error", "--fail",
             "--include", "--verbose", "-k", "-N", "-L", "-sSL"]
    valued = ["-X", "--request", "-H", "--header", "-d", "--data", "--data-raw",
              "--data-binary", "--json", "-F", "--form", "-T", "--upload-file",
              "-w", "--write-out", "-m", "--max-time", "--url", "-o", "--output"]
    values = ["x", "a=b", "Content-Type: application/json", "/dev/null", "-"]
    addresses = [
        "http://127.0.0.1:28100/api", "http://127.0.0.1:28101/",
        "https://localhost:28102/x", "http://[::1]:28100/y",
        "http://127.0.0.1:28103/z", "https://example.com/up",
        "http://127.0.0.1:8123/@evil.com", "127.0.0.1:28100/api",
    ]
    junk = ["junk", "-", "=", "--", "-x", "--proxy=http://evil.example:8080",
            "--connect-to=h:1,c:2", "--attached=y"]

    def second_port(address):
        """Plan 3.4's loopback sentence, read with urlsplit."""
        try:
            parts = urllib.parse.urlsplit(address)
        except ValueError:
            return None
        if parts.scheme.lower() not in ("http", "https"):
            return None
        if parts.hostname not in ("localhost", "127.0.0.1", "::1"):
            return None
        return parts.port

    # the grammar's words, from the plan's own lists: a flag is a bundle of
    # the quiet letters or one of the four long flags; a valued option takes
    # the next word, or an attached value; -o/--output only /dev/null; every
    # other word is an address
    SECOND_FLAGS = re.compile(r"-[sSfivkg]+")

    def second_call(program, words, ports):
        if program != "curl":
            return False
        index = 0
        saw = False
        while index < len(words):
            word = words[index]
            nxt = words[index + 1] if index + 1 < len(words) else None
            if word in ("-o", "--output"):
                if nxt != "/dev/null":
                    return False
                index += 2
                continue
            if word in ("-X", "--request", "-H", "--header", "-d", "--data",
                        "--data-raw", "--data-binary", "--json", "-F", "--form",
                        "-T", "--upload-file", "-w", "--write-out", "-m",
                        "--max-time", "--url"):
                if nxt is None:
                    return False
                if word == "--url":
                    port = second_port(nxt)
                    if port is None or port not in ports:
                        return False
                    saw = True
                index += 2
                continue
            if SECOND_FLAGS.fullmatch(word) is not None or word in (
                "--silent", "--show-error", "--fail", "--include", "--verbose"
            ):
                index += 1
                continue
            head, sep, attached = (
                word.partition("=") if word.startswith("--") else (None, None, None)
            )
            if sep:
                if head not in ("--request", "--header", "--data", "--data-raw",
                                "--data-binary", "--json", "--form", "--upload-file",
                                "--write-out", "--max-time", "--url"):
                    return False
                if head == "--url":
                    port = second_port(attached)
                    if port is None or port not in ports:
                        return False
                    saw = True
                index += 1
                continue
            port = second_port(word)
            if port is None or port not in ports:
                return False
            saw = True
            index += 1
        return saw

    # the corpus draws whole words: a blank inside one word is shell splitting,
    # not a word of the call (T17 holds the space refusal of the regex)
    for _i in range(2000):
        words = []
        for _w in range(rng.randrange(1, 6)):
            pick = rng.random()
            if pick < 0.3:
                words.append(rng.choice(flags))
            elif pick < 0.55:
                option = rng.choice(valued)
                words.append(option)
                if rng.random() < 0.8:
                    words.append(rng.choice(values))
            elif pick < 0.85:
                words.append(rng.choice(addresses))
            else:
                words.append(rng.choice(junk))
        program = rng.choice(("curl", "curl", "curl", "wget", "nc"))
        mine = wc.loopback_call(program, words, PORTS)
        theirs = second_call(program, words, PORTS)
        assert mine == theirs, (program, words, mine, theirs)


def test_input_strings_walks_every_string_at_any_depth():
    """The one walk of a tool input (WR-rules-secrets-C1-3): values and dict
    keys at any depth, lists and tuples descended, non-strings skipped."""
    nested = {
        "url": "https://example.com/",
        "meta": {"k": ["a", ("b",), {"deep": "end"}], "n": 7},
        "marked key": "marked value",
    }
    strings = wc.input_strings(nested)
    for wanted in (
        "https://example.com/",
        "url",
        "meta",
        "k",
        "a",
        "b",
        "deep",
        "end",
        "marked key",  # a key is a string of the input too
        "marked value",
    ):
        assert wanted in strings, (wanted, strings)
    assert 7 not in strings and None not in strings
    assert wc.input_strings("plain") == ["plain"]
    assert wc.input_strings([["deep"], 5, None]) == ["deep"]
    assert wc.input_strings({"x": {"y": {"z": "bottom"}}}).count("bottom") == 1
    assert wc.input_strings(5) == []
    assert wc.input_strings(None) == []
    assert wc.input_strings({"k": "v"}) == ["k", "v"]  # the key, then the value


def test_t17_net_candidates():
    """The net's candidates, taken by the word's characters alone (the fifth
    round, parts A and B): every word but an address is searched — and, for
    wget, but a writer's value; curl's exemption is gone
    (widen-rules-secrets-r5-C1-1). The candidates are the word itself, the
    suffixes of a one-dash word from its third character on, the ``=``
    value of a ``--`` word, the fields after each ``@`` and ``<``, the
    brace runs, and the path of a ``file:`` address. No option table and no
    option grammar is read."""
    from vsdd.rules import secrets as sec

    for args in (
        ["-T", ".env"],
        ["-T.env"],
        ["-sT", ".env"],
        ["-sT.env"],
        ["-K", ".env"],
        ["--upload-file", ".env"],
        ["--upload-file=.env"],
        ["--config=.env"],
        ["-F", "f=@.env"],
        ["--form", "f=<.env"],
        ["--form=f=@.env"],
        ["-d", "@.env"],
        ["-d@.env"],
        ["--data-binary", "@.env"],
        ["--json=@.env"],
        ["--data-urlencode", "k@.env"],
        ["--data-urlencode=k@.env"],
        ["-m", "5", "-T", ".env"],
        ["-H", "", "-T", ".env"],
        ["-A", "", "-T", ".env"],
        ["--header", "", "-T", ".env"],
        ["-d", "", "@.env"],  # the empty word spent -d's turn: the net still carries it
        ["-O", "-T", ".env", "https://x"],
        ["-sSO", "-T", ".env", "https://x"],
        ["-OT.env"],
        ["-sO", "-H", "@.env", "https://x"],
        ["-O", "-d", "@.env", "https://x"],
        ["-H", "@.env"],
        ["-H@.env"],
        ["--header", "@.env"],
        ["--header=@.env"],
        ["--proxy-header", "@.env"],
        ["-w", "@.env"],
        ["-w@.env"],
        ["-sw", "@.env"],
        ["--write-out", "@.env"],
        ["--data-raw", "@.env"],  # refused all the same: the net reads no table
        ["--data-raw=.env"],
        ["--form-string", "f=@.env"],
        ["--data-ascii", "@.env"],
        ["--data-ascii=@.env"],
        ["--url-query", "@.env"],
        ["--url-query", "k@.env"],
        ["--variable", "k@.env"],
        ["-F", "f=@.env;type=text/plain"],
        ["--form", "f=@.env;filename=notes.txt"],
        ["--form=f=<.env;type=t"],
        ["-Tca.pem"],  # the glued tail is a candidate wherever it stands
        ["-ocert.pem"],
    ):
        found = sec._web_file_words("curl", args)
        assert ".env" in found or ".pem" in found, (args, found)
    for args in (
        ["-i", ".env"],
        ["-i.env"],
        ["-qi", ".env"],
        ["--input-file", ".env"],
        ["--input-file=.env"],
        ["--post-file=.env"],
        ["--body-file", ".env"],
        ["-Xi.env"],  # an accepted refusal: the reader row reads no file
        ["-O.env"],
        ["--post-f", "-O.env"],
    ):
        assert ".env" in sec._web_file_words("wget", args), args
    # curl keeps no writer's exemption (widen-rules-secrets-r5-C1-1): every
    # word but an address is searched, a writer's destination among them,
    # behind any option
    for wanted, args in (
        (".env", ["-o", ".env"]),
        (".env", ["--output", ".env"]),
        (".env", ["-H", "-o", ".env"]),
        (".env", ["-sS", "--header", "-o", ".env"]),
        ("h.key", ["--dump-header", "h.key"]),
        ("jar.pem", ["--cookie-jar", "jar.pem"]),
        ("corp-ca.pem", ["--cacert", "corp-ca.pem"]),
        ("body.pem", ["-sSLo", "body.pem"]),
    ):
        assert wanted in sec._web_file_words("curl", args), args
    # wget's writer's value is still not searched (E2), whatever option
    # precedes it
    for args in (
        ["-O", ".env"],
        ["-o", "o.pem"],
        ["-a", "app.log"],
        ["--output-document", ".env"],
        ["--output-file", "o.pem"],
        ["--append-output", "app.log"],
        ["--ca-certificate", "corp-ca.pem"],
        ["-qO", "server.pem"],
    ):
        assert ".env" not in sec._web_file_words("wget", args), args
    # E2's conditions are wget's: a word that begins -, holds :, { or [ is
    # searched
    assert ".env" in sec._web_file_words("wget", ["-o", "-T", ".env", "https://x"])
    assert "out:1.pem" in sec._web_file_words("wget", ["-o", "out:1.pem", "https://x"])
    assert "/x/.env" in sec._web_file_words("wget", ["-o", "file:///x/.env"])
    # curl: no exemption and no condition — the word after a writer word is
    # judged, with --proto-default in the segment or not
    assert "/x/.env" in sec._web_file_words(
        "curl", ["--proto-default", "file", "-o", "/x/.env"]
    )
    assert "/x/.env" in sec._web_file_words("curl", ["--proto-d", "file", "-o", "/x/.env"])
    assert "/x/.env" in sec._web_file_words("curl", ["-o", "/x/.env"])
    # an address with a network scheme is no file word and gives no candidate
    assert sec._web_file_words("curl", ["-sS", "https://example.com/.envrc"]) == ["-sS", "S"]
    assert sec._web_file_words("curl", ["HTTPS://x/.env"]) == []
    # a file: address is never exempt, and its path is a candidate
    assert "/x/.env" in sec._web_file_words("curl", ["file:///x/.env"])
    assert "/home/x/.env" in sec._web_file_words("wget", ["file://localhost/home/x/.env"])
    # the brace runs, as typed, no quote taken off, no glued rebuild
    found = sec._web_file_words("curl", ["-T", "{README.md,.env}", "u"])
    assert "README.md" in found and ".env" in found
    assert set(sec._candidate_names("{,.}env")) == {".", "env"}
    assert ".env" not in sec._web_file_words("curl", ["-T", "{,.}env", "u"])
    assert ".env" in sec._web_file_words("wget", ["-i", "{a,b}.env", "u"])
    assert '"a":1' in sec._web_file_words("curl", ["-d", '{"a":1}', "u"])
    # a comma list in a form field's '@' value: each element a candidate
    for args, wanted in (
        (["-F", "f=@README.md,.env"], (".env", "README.md")),
        (["-F", "f=@.env,README.md"], (".env", "README.md")),
        (["--form=f=@a.env,b.env"], ("a.env", "b.env")),
        (['-F', 'f=@"a,b.env"'], ("a,b.env",)),
    ):
        found = sec._web_file_words("curl", args)
        for name in wanted:
            assert name in found, (args, name, found)
    # a candidate longer than 4096 characters is no file name and is skipped
    long_words = sec._candidate_names("-o" + "x" * 5000)
    assert len(long_words) == 4096 and max(len(text) for text in long_words) <= 4096
    assert sec._candidate_names("." * 5000) == []  # a bare word: no derived text
    # the glued tail is a candidate of a one-dash word wherever it stands
    assert "a.pem" in sec._candidate_names("-Oa.pem")
    # non-iterable args: an empty answer, never a raise
    assert sec._web_file_words("curl", 5) == []
    assert sec._web_file_words("curl", object()) == []
    assert sec._web_file_words("curl", [None, 5, ""]) == []
    assert sec._web_file_words("curl", None) == []
    assert sec._web_file_words(None, ["-T", ".env"]) == []
    # the same guard on every webcalls reader (widen-rules-secrets-r3-C1-2)
    assert wc.addresses(5) == ()
    assert wc.addresses(object()) == ()
    assert wc.upload_flag("curl", 5) is None
    assert wc.upload_flag("curl", object()) is None
    assert wc.loopback_call("curl", 5, PORTS) is False
    assert wc.loopback_call("curl", object(), PORTS) is False


def test_the_net_imports_no_table():
    """Part A: the net reads no option table and no option grammar. The
    safe table and the places walk are gone from ``webcalls``, and the
    net's module binds none of the valued tables: putting any read of a
    table back into the net is the break of the shell file's independence
    test."""
    from vsdd.rules import secrets as sec
    from vsdd.rules import secrets
    import inspect

    assert not hasattr(wc, "SAFE_VALUE_OPTIONS")
    assert not hasattr(wc, "safe_words")
    assert not hasattr(wc, "option_places")
    source = inspect.getsource(secrets)
    for table in (
        "_CURL_VALUED_SHORT", "_CURL_VALUED_LONG",
        "_WGET_VALUED_SHORT", "_WGET_PLACES_LONG",
        "SAFE_VALUE_OPTIONS", "safe_words", "option_places",
    ):
        assert table not in source, table
    # the writer words of the net, by spelling
    assert sec._writer_word("curl", "-sSLo")
    assert sec._writer_word("curl", "-D")
    assert sec._writer_word("curl", "--cacert")
    assert not sec._writer_word("curl", "--outp")
    assert not sec._writer_word("curl", "-ocert.pem")
    assert sec._writer_word("wget", "-qO")
    assert sec._writer_word("wget", "--ca-certificate")
    assert not sec._writer_word("wget", "-Oa.pem")
    assert not sec._writer_word("http", "-o")




def test_t17_loopback_upload_globs_get_no_permit():
    """A ``-T`` value holding ``{`` or ``[`` gets no loopback permit
    (widen-rules-secrets-r4-C1-3): curl expands it and uploads every name."""
    assert wc.loopback_call("curl", ["-T", "{a,b}", "http://127.0.0.1:28100/"],
                            PORTS) is False
    assert wc.loopback_call("curl", ["-T", "x[0-9]", "http://127.0.0.1:28100/"],
                            PORTS) is False
    assert wc.loopback_call("curl", ["--upload-file={a,b}", "http://127.0.0.1:28100/"],
                            PORTS) is False
    # a plain upload value on a recorded port keeps its permit: the brace
    # and bracket values are the distinguishing cases
    assert wc.loopback_call("curl", ["--upload-file", "plain", "http://127.0.0.1:28100/"],
                            PORTS) is True
    assert wc.loopback_call("curl", ["-T", "plain", "http://127.0.0.1:28100/"],
                            PORTS) is True


FIXTURES = Path(__file__).resolve().parent / "fixtures" / "rules-secrets"

_CURL_HELP_LINE = re.compile(r"^ *(?:-(\w), *)?--([\w.-]+)(\s+.*)?$")
_WGET_SHORT_LINE = re.compile(r"^ *-(\w),\s*--([\w.-]+?)(?:=(\S+))?\s")
_WGET_LONG_LINE = re.compile(r"^ *--([\w.-]+?)=")


def _curl_requires_parameter(path):
    """The recorded answers that correct the help: long options the help
    prints with no metavar, yet curl needs a value for them
    (widen-rules-secrets-r4-C1-1). One name per line, comments introduced
    by ``#``."""
    names = set()
    text = path.read_text(encoding="utf-8")
    assert "requires parameter" in text, path
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or not stripped:
            continue
        names.add(stripped.lstrip("-"))
    return names


def _curl_manual(path):
    """The short letters (valued and flags) and the valued long names of a
    recorded ``curl --help all``: an option is valued when the manual gives
    it a ``<metavar>`` or a ``[bracketed]`` one. Unfolded: the recorded
    ``requires parameter`` corrections are the caller's."""
    valued_short, valued_long, flag_short = set(), set(), set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        match = _CURL_HELP_LINE.match(line)
        if match is None:
            continue
        letter, name, meta = match.groups()
        valued = meta is not None and meta.lstrip().startswith(("<", "["))
        if letter:
            (valued_short if valued else flag_short).add(letter)
        if valued:
            valued_long.add(name)
    return valued_short, valued_long, flag_short


def _curl_tables():
    """The corrected tables the module is built from: the recorded help with
    the recorded ``requires parameter`` answers folded in."""
    valued_short, valued_long, flag_short = _curl_manual(
        FIXTURES / "curl-8.5.0-help-all.txt"
    )
    corrections = _curl_requires_parameter(
        FIXTURES / "curl-8.5.0-requires-parameter.txt"
    )
    return valued_short, valued_long | corrections, flag_short, corrections


def _wget_manual(path):
    """The valued short letters and the valued long names of a recorded
    ``wget --help``: an option is valued when the manual spells it
    ``--name=METAVAR``, behind a short option or alone."""
    valued_short, valued_long = set(), set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        match = _WGET_SHORT_LINE.match(line)
        if match is not None:
            if match.group(3) is not None:
                valued_short.add(match.group(1))
                valued_long.add(match.group(2))
        match = _WGET_LONG_LINE.match(line)
        if match is not None:
            valued_long.add(match.group(1))
    return valued_short, valued_long


CURL_POSITIONS = (
    ["-T", ".env"],
    ["-d", "@.env"],
    ["--data-binary", "@.env"],
    ["-F", "f=@.env"],
    ["-F", "f=<.env"],
    ["-K", ".env"],
    ["-H", "@.env"],
    ["--data-urlencode", "k@.env"],
)
WGET_POSITIONS = (
    ["-i", ".env"],
    ["--post-file", ".env"],
    ["--body-file", ".env"],
)


def _curl_spellings():
    """Every curl option the corrected fixtures name, valued or not, in each
    spelling the grammar allows: a valued letter separate, glued and inside
    a cluster; a flag letter separate and inside a cluster; a valued long
    separate and with ``=``; a flag long separate."""
    valued_short, valued_long, flag_short, _corrections = _curl_tables()
    out = []
    for letter in sorted(valued_short):
        out.append([f"-{letter}", "/tmp/probe-out"])
        out.append([f"-{letter}/tmp/probe-out"])
        out.append([f"-sS{letter}", "/tmp/probe-out"])
    for letter in sorted(flag_short):
        out.append([f"-{letter}"])
        out.append([f"-sS{letter}"])
    for name in sorted(valued_long):
        out.append([f"--{name}", "x"])
        out.append([f"--{name}=x"])
    for name in sorted(_curl_flag_long_names(valued_long)):
        out.append([f"--{name}"])
    return out


def _curl_flag_long_names(valued_long):
    """The long names the recorded manual lists without a metavar, and with
    no short option of their own."""
    flag_long = set()
    for line in (FIXTURES / "curl-8.5.0-help-all.txt").read_text(
        encoding="utf-8"
    ).splitlines():
        if line.startswith("#"):
            continue
        match = _CURL_HELP_LINE.match(line)
        if match is None:
            continue
        letter, name, meta = match.groups()
        valued = meta is not None and meta.lstrip().startswith(("<", "["))
        if not valued and letter is None:
            flag_long.add(name)
    return flag_long - valued_long


def _wget_spellings():
    valued_short, _valued_long = _wget_manual(FIXTURES / "wget-1.25.0-help.txt")
    out = []
    for letter in sorted(valued_short):
        out.append([f"-{letter}", "x"])
        out.append([f"-{letter}x"])
        out.append([f"-nv{letter}", "x"])
    return out


def test_help_fixtures_derive_the_tables():
    """The recorded help texts of the two programs are the source the
    module's tables claim to be read from: the valued letters and names are
    derived from the fixtures and compared with the tables. The derivation
    takes nothing from the module, so a letter the table misplaces fails
    here (widen-rules-secrets-r3-C2-1 part 1, -r3-C1-2 part 1); the recorded
    ``requires parameter`` answers are the whole difference between the raw
    help and the module's curl table (widen-rules-secrets-r4-C1-1)."""
    curl_short, curl_long, _flags = _curl_manual(FIXTURES / "curl-8.5.0-help-all.txt")
    assert "8.5.0" in (FIXTURES / "curl-8.5.0-help-all.txt").read_text(encoding="utf-8")
    assert curl_short == set(wc._CURL_VALUED_SHORT), sorted(
        curl_short ^ set(wc._CURL_VALUED_SHORT)
    )
    # the corrected manual is the module's table exactly, and the recorded
    # answers are the whole correction of the raw help
    corrections = _curl_requires_parameter(
        FIXTURES / "curl-8.5.0-requires-parameter.txt"
    )
    assert set(wc._CURL_VALUED_LONG) == curl_long | corrections, (
        sorted(set(wc._CURL_VALUED_LONG) - (curl_long | corrections)),
        sorted((curl_long | corrections) - set(wc._CURL_VALUED_LONG)),
    )
    assert set(wc._CURL_VALUED_LONG) - curl_long == corrections, (
        sorted(set(wc._CURL_VALUED_LONG) - curl_long),
    )
    # the regression of widen-rules-secrets-r3-C2-1: -O takes no value
    assert "O" not in curl_short
    # wget's 18 valued letters, X among them, and every valued long walked
    wget_short, wget_long = _wget_manual(FIXTURES / "wget-1.25.0-help.txt")
    assert "1.25.0" in (FIXTURES / "wget-1.25.0-help.txt").read_text(encoding="utf-8")
    assert wget_short == set(wc._WGET_VALUED_SHORT), sorted(
        wget_short ^ set(wc._WGET_VALUED_SHORT)
    )
    assert wget_long == set(wc._WGET_PLACES_LONG), (
        sorted(wget_long - set(wc._WGET_PLACES_LONG)),
        sorted(set(wc._WGET_PLACES_LONG) - wget_long),
    )


