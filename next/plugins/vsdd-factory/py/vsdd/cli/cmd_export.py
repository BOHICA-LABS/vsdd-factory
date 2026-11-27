"""``vsdd export pdf`` on the command line (package T5; commands/export-pdf.md).

The handler is :mod:`vsdd.export`: the command module only parses the call,
checks the source and the stylesheet, and hands the engine runner the tail.
D3 is the reader's law — the tool reads Markdown itself, by a closed grammar,
and no raw HTML reaches the page — and D4 the page's: the charset, the
content-security-policy, the ``base``, the title, the style, the body.

The caller is not checked here: who may call the command is the hook runner's
answer from the ``[callers]`` table (gate-guard, package H6).
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from ..cli.dispatch import Command, Refuse, Reply
from ..export import engine
from ..export.markdown import to_html
from ..frontmatter import FrontmatterError, split as split_frontmatter

_SUMMARY = "convert a Markdown report to PDF"

#: The stylesheet every page carries unless the call names one. It sets the
#: ``@page`` margin (the only margin a printed page honours, trial F2) and
#: nothing that would reach outside the page: no ``url(``, no ``@import``.
NEUTRAL_CSS = """@page { margin: 18mm; }
body { margin: 0; color: #14181d; font-family: Helvetica, Arial, sans-serif; font-size: 11pt; line-height: 1.45; }
h1, h2, h3, h4, h5, h6 { line-height: 1.25; margin: 1.1em 0 0.3em; page-break-after: avoid; }
p { margin: 0.35em 0; }
pre { white-space: pre-wrap; }
code { font-family: Menlo, Consolas, monospace; font-size: 0.92em; }
blockquote { margin: 0.4em 0 0.4em 0; border-left: 3px solid #c8ccd0; padding-left: 10px; color: #40484f; }
table { border-collapse: collapse; }
th, td { border: 1px solid #c8ccd0; padding: 4px 8px; }"""

#: The second defence of D4: no script, frame or refresh survives printing.
CSP = (
    '<meta http-equiv="Content-Security-Policy" '
    'content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data: file:">'
)


def page(body: str, *, title: str, css: str, base: str) -> str:
    """The whole page of D4, in order: charset, CSP, base, title, style, body."""
    return (
        "<!doctype html>\n"
        "<html lang=\"en\">\n"
        "<head>\n"
        '<meta charset="utf-8">\n'
        f"{CSP}\n"
        f'<base href="{_esc(base, quote=True)}">\n'
        f"<title>{_esc(title)}</title>\n"
        "<style>\n"
        f"{css}\n"
        "</style>\n"
        "</head>\n"
        "<body>\n"
        f"{body}\n"
        "</body>\n"
        "</html>\n"
    )


def _esc(text: str, *, quote: bool = False) -> str:
    out = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if quote:
        out = out.replace('"', "&quot;")
    return out


def _configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("file", metavar="<file.md>", help="the Markdown report")
    parser.add_argument(
        "--css", metavar="<file>", default=None, help="a stylesheet of the project's own"
    )
    parser.add_argument(
        "--out",
        metavar="<file.pdf>",
        default=None,
        help="where the PDF goes (beside the source, by default)",
    )
    parser.add_argument("--replace", action="store_true", help="replace an existing target")


def _absolute(value: str, start: Path) -> Path:
    """``value`` made absolute against the invocation's start directory. No
    symlink is resolved: the target's own name is what the refusal of an
    existing symlink or directory must see."""
    path = Path(value)
    if not path.is_absolute():
        path = start / path
    return path


def _css_cap() -> int:
    """The design-system cap of the artifact registry: one stylesheet's size.

    There is no fallback: a registry without the row is a broken policy, not
    a permission to assume a number.
    """
    from ..policy import load as load_policy

    row = load_policy("artifacts").get("design-system", {})
    try:
        return int(row["max_bytes"])
    except (KeyError, TypeError, ValueError) as exc:
        raise Refuse(
            "the design-system cap of policy/artifacts.toml is unreadable"
        ) from exc


def _stylesheet(path: str) -> str:
    text = engine.read_source(Path(path), suffixes=(".css",), decode=True)
    cap = _css_cap()
    if len(text.encode("utf-8")) > cap:
        raise Refuse(f"{path} is over {cap} bytes")
    # HTML ends a style element at a case-insensitive end tag, so the check
    # is case-insensitive too.
    if re.search(r"</style", text, re.IGNORECASE):
        raise Refuse(f"{path} holds </style; a stylesheet closes its own element")
    return text


def _run(inv, args: argparse.Namespace) -> Reply:
    engine.require_node(inv.environ)
    source = _absolute(args.file, inv.start)
    text = engine.read_source(source, suffixes=(".md",), decode=True)
    css = (
        NEUTRAL_CSS
        if args.css is None
        else _stylesheet(str(_absolute(args.css, inv.start)))
    )
    meta: dict = {}
    try:
        meta, _body = split_frontmatter(text)
    except FrontmatterError:
        meta = {}
    body, warnings = to_html(text)
    out = _absolute(args.out, inv.start) if args.out is not None else None
    target = engine.resolve_target(
        source,
        fmt="pdf",
        out=out,
        replace=bool(args.replace),
        root=inv.root,
    )

    def build(private: Path) -> list[str]:
        page_path = private / "page.html"
        # Resources sit beside the file the link names, so the base follows
        # the resolved source; the target above stays beside the link.
        base = source.resolve().parent.as_uri() + "/"
        title = meta.get("title")
        page_path.write_text(
            page(
                body,
                title=title if isinstance(title, str) else source.stem,
                css=css,
                base=base,
            ),
            encoding="utf-8",
        )
        return [
            "npx",
            "--no",
            "--",
            engine.ENGINE_PINS["pdf"],
            "pdf",
            page_path.as_uri(),
            str(private / "out.pdf"),
        ]

    result, code = engine.deliver(
        build,
        source=source,
        target=target,
        fmt="pdf",
        engine=engine.ENGINE_PINS["pdf"],
        setup_kind="pdf",
        replace=bool(args.replace),
        warnings=warnings,
        environ=inv.environ,
    )
    return Reply.of(result, code)


COMMANDS = (
    Command(
        words=("export", "pdf"),
        summary=_SUMMARY,
        run=_run,
        configure=_configure,
        needs="initialised",
    ),
)
