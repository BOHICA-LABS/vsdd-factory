"""The one reader of web addresses (plan widen wave 2 ``rules-secrets.md``
3.4). The secrets rule's grammar for addresses, loopback targets and uploads:
everything here is a closed form — what it does not accept is refused, never
guessed — and no function raises. An unexpected argument word is skipped, a
fault is answered ``None``/``False`` (fail closed).
"""

from __future__ import annotations

import os
import re
from collections.abc import Collection, Sequence

__all__ = [
    "addresses",
    "input_strings",
    "loopback_port",
    "upload_flag",
    "loopback_call",
]

#: A loopback http address: the whole text (3.4). The path part holds no
#: whitespace, no backslash and no ``@``.
_LOOPBACK_RE = re.compile(
    r"(?i)https?://(?:localhost|127\.0\.0\.1|\[::1\]):(\d{1,5})(?:/[^\s\\@]*)?"
)

#: curl's short flag bundle of the loopback grammar (3.4): the quiet letters
#: only — ``-L`` is refused, for it follows a 307/308 redirect and resends
#: the request body to any host (WR-rules-secrets-5).
_FLAG_BUNDLE_RE = re.compile(r"-[sSfivkg]+")

#: curl's plain flags of the upload grammar (3.4).
_CURL_FLAGS = frozenset({"--silent", "--show-error", "--fail", "--include", "--verbose"})

#: curl's options that take the next word as their value (3.4).
_CURL_VALUED = (
    "-X", "--request", "-H", "--header", "-d", "--data", "--data-raw",
    "--data-binary", "--json", "-F", "--form", "-T", "--upload-file",
    "-w", "--write-out", "-m", "--max-time", "--url",
)

_SCHEMES = ("http://", "https://")


def addresses(args: Sequence[str]) -> tuple[str, ...]:
    """Each word, and the value of a ``--name=value`` word, that begins
    ``http://`` or ``https://`` in any case. Non-string words are skipped."""
    if not isinstance(args, (list, tuple)):
        return ()
    found: list[str] = []
    for word in args or ():
        if not isinstance(word, str) or not word:
            continue
        lower = word.lower()
        if lower.startswith(_SCHEMES):
            found.append(word)
            continue
        if lower.startswith("--") and "=" in word:
            value = word.partition("=")[2]
            if value.lower().startswith(_SCHEMES):
                found.append(value)
    return tuple(found)


def loopback_port(address) -> int | None:
    """The port, when ``address`` matches the whole loopback form; ``None``
    otherwise."""
    if not isinstance(address, str):
        return None
    match = _LOOPBACK_RE.fullmatch(address)
    if match is None:
        return None
    try:
        return int(match.group(1))
    except ValueError:  # pragma: no cover - \d{1,5} always converts
        return None


def upload_flag(program: str, args) -> str | None:
    """The first upload word of a ``curl`` or ``wget`` call, found by
    spelling alone (widen-rules-secrets-r4-C1-7 part 8, the fifth round):
    for curl a word of one leading ``-`` that holds ``d``, ``F`` or ``T``
    anywhere after the dash — ``-4d`` and ``-Od`` are uploads as ``-sSd``
    is — and a word ``--X`` or ``--X=v`` whose ``X`` is a prefix, one
    character or longer, of ``data``, ``data-ascii``, ``data-binary``,
    ``data-raw``, ``data-urlencode``, ``form``, ``form-string``, ``json``
    or ``upload-file``, or begins with one of those names; for wget a word
    ``--X`` or ``--X=v`` whose ``X`` is a prefix of ``post-data``,
    ``post-file``, ``body-data`` or ``body-file``, or begins with one of
    them (wget's ``-T`` is a timeout, D6). The cost of the spelling-blind
    curl form is an agent's glued word whose value holds one of the three
    letters (``-XGET``, ``-odownload.html``, ``-HContent-Type:text/plain``):
    an upload too, whose fix names the separate spelling."""
    if not isinstance(program, str):
        return None
    if not isinstance(args, (list, tuple)):
        return None
    name = os.path.basename(program)
    for word in args or ():
        if not isinstance(word, str) or not word.startswith("-"):
            continue
        if name == "curl":
            if not word.startswith("--") and any(
                letter in word[1:] for letter in "dFT"
            ):
                return word
            if _long_prefix_upload(word, _UPLOAD_NAMES["curl"]):
                return word
        elif name == "wget":
            if _long_prefix_upload(word, _UPLOAD_NAMES["wget"]):
                return word
    return None


#: The long upload names each program's abbreviation is read against: a
#: word ``--X`` or ``--X=v`` qualifies when ``X`` is a prefix of one of
#: these names or begins with one (wget 1.25.0 and curl accept any
#: unambiguous prefix of a long option).
_UPLOAD_NAMES = {
    "curl": (
        "data", "data-ascii", "data-binary", "data-raw", "data-urlencode",
        "form", "form-string", "json", "upload-file",
    ),
    "wget": ("post-data", "post-file", "body-data", "body-file"),
}


def _long_prefix_upload(word: str, names) -> bool:
    """Whether the word ``--X`` or ``--X=v`` names an upload by abbreviation:
    ``X`` a prefix, one character or longer, of a name, or beginning with
    one."""
    if not word.startswith("--"):
        return False
    body = word.partition("=")[0][2:]
    if not body:
        return False
    return any(
        body == option or body.startswith(option) or option.startswith(body)
        for option in names
    )


# ---------------------------------------------------------------------------
# The recorded option tables of curl and wget (WR-rules-secrets-C2-1). No
# product code reads the four tables of this section: they are the recorded
# manuals (`curl --help all` 8.5.0, `wget --help` 1.25.0) in table form,
# kept because the tests derive them from the recorded help fixtures
# (``test_help_fixtures_derive_the_tables``) and patch them, proving the
# secrets rule's net independent of any option table. The product code of
# this module reads only ``_CURL_VALUED``, for the closed grammar of the
# loopback grant (:func:`loopback_call`); the hosts that are logged come
# from :func:`addresses`, which reads no table; and the secrets rule's net
# reads none of it to refuse.
# ---------------------------------------------------------------------------

#: curl's short options that take a value (curl 8.5.0), recorded: every
#: short option the manual lists is either here or a lone flag. No product
#: code reads this table; the tests derive it from the help fixture.
_CURL_VALUED_SHORT = frozenset("ACDEFHKPQTUXYbcdehmortuwxyz")

#: curl's long options that take a value (the same manual): the next word,
#: or the text after ``=``.
_CURL_VALUED_LONG = frozenset((
    "abstract-unix-socket", "alt-svc", "aws-sigv4", "cacert", "capath",
    "cert", "cert-type", "ciphers", "config", "connect-timeout",
    "connect-to", "continue-at", "cookie", "cookie-jar", "create-file-mode",
    "crlfile", "curves", "data", "data-ascii", "data-binary", "data-raw",
    "data-urlencode", "delegation", "dns-interface", "dns-ipv4-addr",
    "dns-ipv6-addr", "dns-servers", "doh-url", "dump-header", "egd-file",
    "engine", "etag-compare", "etag-save", "expect100-timeout",
    "form", "form-string", "ftp-account", "ftp-alternative-to-user",
    "ftp-method", "ftp-port", "ftp-ssl-ccc-mode", "haproxy-clientip",
    "happy-eyeballs-timeout-ms",
    "header", "help", "hostpubmd5",
    "hostpubsha256", "hsts", "interface", "ipfs-gateway", "json",
    "keepalive-time", "key", "key-type", "krb", "libcurl", "limit-rate",
    "local-port", "login-options", "mail-auth", "mail-from", "mail-rcpt",
    "max-filesize", "max-redirs", "max-time", "netrc-file", "noproxy",
    "oauth2-bearer", "output", "output-dir", "parallel-max", "pass",
    "pinnedpubkey", "preproxy", "proto", "proto-default", "proto-redir",
    "proxy", "proxy-cacert", "proxy-capath", "proxy-cert", "proxy-cert-type",
    "proxy-ciphers", "proxy-crlfile", "proxy-header", "proxy-key",
    "proxy-key-type", "proxy-pass", "proxy-pinnedpubkey", "proxy-service-name",
    "proxy-tls13-ciphers", "proxy-tlsauthtype", "proxy-tlspassword",
    "proxy-tlsuser", "proxy-user", "proxy1.0", "pubkey", "quote",
    "random-file", "range", "rate", "referer", "request", "request-target",
    "resolve", "retry", "retry-delay", "retry-max-time", "sasl-authzid",
    "service-name", "socks4", "socks4a", "socks5", "socks5-gssapi-service",
    "socks5-hostname", "speed-limit", "speed-time", "stderr",
    "telnet-option", "tftp-blksize", "time-cond", "tls-max",
    "tls13-ciphers", "tlsauthtype", "tlspassword", "tlsuser", "trace",
    "trace-ascii", "trace-config", "unix-socket", "upload-file", "url",
    "url-query", "user", "user-agent", "variable", "write-out",
))

#: wget's short options that take a value (GNU Wget 1.25.0 ``wget --help``,
#: widen-rules-secrets-r3-C1-2), recorded. The set is the manual's 18 valued
#: letters, ``X`` for ``--exclude-directories`` among them (the same finding,
#: part 1 confirmed). No product code reads this table; the tests derive it
#: from the help fixture and patch it.
_WGET_VALUED_SHORT = frozenset("ABDIOPQRTUXaeilotw")

#: wget's valued long options, from the same recorded manual: every long the
#: help spells ``--name=METAVAR`` (widen-rules-secrets-r4-C1-1, case 2).
#: No product code reads this table; the tests derive it from the help
#: fixture and patch it.
_WGET_PLACES_LONG = frozenset((
    "accept", "accept-regex", "append-output", "backups", "base",
    "bind-address", "body-data", "body-file", "ca-certificate",
    "ca-directory", "certificate", "certificate-type", "ciphers",
    "compression", "config", "connect-timeout", "crl-file", "cut-dirs",
    "default-page", "directory-prefix", "dns-timeout", "domains",
    "exclude-directories", "exclude-domains", "execute", "follow-tags",
    "ftp-password", "ftp-user", "header", "http-password", "http-user",
    "ignore-tags", "include-directories", "input-file", "level",
    "limit-rate", "load-cookies", "local-encoding", "method",
    "output-document", "output-file", "password", "pinnedpubkey",
    "post-data", "post-file", "prefer-family", "private-key",
    "private-key-type", "progress", "proxy-password", "proxy-user", "quota",
    "random-file", "read-timeout", "referer", "regex-type", "reject",
    "reject-regex", "rejected-log", "remote-encoding", "report-speed",
    "restrict-file-names", "retry-on-http-error", "save-cookies",
    "secure-protocol", "start-pos", "timeout", "tries", "use-askpass",
    "user", "user-agent", "wait", "waitretry", "warc-dedup", "warc-file",
    "warc-header", "warc-max-size", "warc-tempdir",
))

def loopback_call(program: str, args, ports: Collection[int]) -> bool:
    """Whether the call is a curl whose every word is a flag, a valued option
    with its value (the next word, or ``--name=value``) or an address, there
    is an address, and each address and ``--url`` value is loopback on a port
    of ``ports`` (3.4). ``-o``/``--output`` is accepted only with
    ``/dev/null``. Anything outside the grammar is refused."""
    if not isinstance(program, str) or os.path.basename(program) != "curl":
        return False
    if not isinstance(args, (list, tuple)):
        return False
    words = [word for word in (args or ()) if isinstance(word, str)]
    index = 0
    saw_address = False
    count = len(words)
    while index < count:
        word = words[index]
        if word in ("-o", "--output"):
            if index + 1 >= count or words[index + 1] != "/dev/null":
                return False
            index += 2
            continue
        if word in _CURL_VALUED:
            if index + 1 >= count:
                return False
            value = words[index + 1]
            if word in ("-T", "--upload-file") and _holds_brace_or_range(value):
                return False
            if word == "--url" and not _port_holds(value, ports):
                return False
            if word == "--url" and value.lower().startswith(_SCHEMES):
                saw_address = True
            index += 2
            continue
        if word in _CURL_FLAGS or (
            not word.startswith("--") and _FLAG_BUNDLE_RE.fullmatch(word) is not None
        ):
            index += 1
            continue
        if word.lower().startswith(_SCHEMES):
            if not _port_holds(word, ports):
                return False
            saw_address = True
            index += 1
            continue
        if word.startswith("--") and "=" in word:
            name, _sep, value = word.partition("=")
            if name not in _CURL_VALUED:
                # curl 8.5.0 refuses ``--name=value`` for an option that
                # takes no attached value (WR-rules-secrets-5)
                return False
            if name == "--url":
                if not _port_holds(value, ports):
                    return False
                if value.lower().startswith(_SCHEMES):
                    saw_address = True
            if name == "--upload-file" and _holds_brace_or_range(value):
                return False
            index += 1
            continue
        return False
    return saw_address


def _holds_brace_or_range(value) -> bool:
    """Whether an upload value carries one of curl's glob characters
    (widen-rules-secrets-r4-C1-3): without ``-g`` curl expands ``{a,b}``
    lists and ``[x-y]`` ranges, so more files ride than the words name."""
    return isinstance(value, str) and ("{" in value or "[" in value)


def _port_holds(text: str, ports: Collection[int]) -> bool:
    port = loopback_port(text)
    return port is not None and port in ports


def input_strings(value) -> list[str]:
    """Every string of a tool input, at any depth, keys included (5.4 S4,
    made the one walker of a tool input by WR-rules-secrets-C1-3: the
    secrets rule and the auto-allow rule both read through it). Never
    raises: a value of another shape contributes nothing."""
    strings: list[str] = []
    _walk_input_strings(value, strings)
    return strings


def _walk_input_strings(value, strings: list[str]) -> None:
    """The recursion of :func:`input_strings`; a list it appends into."""
    if isinstance(value, str):
        strings.append(value)
    elif isinstance(value, dict):
        for key, item in value.items():
            _walk_input_strings(key, strings)
            _walk_input_strings(item, strings)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _walk_input_strings(item, strings)
