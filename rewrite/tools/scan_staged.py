"""Scans what is staged for keys, account details and the markers of the user's private instruction text.

Usage: python3 -B rewrite/tools/scan_staged.py          (the staged files, as staged)
       python3 -B rewrite/tools/scan_staged.py --tree   (every modified or untracked file under rewrite/ and next/)

Run before every commit (rewrite/STATE.md, "Commits"). Exit 0: nothing found. Exit 1: a hit to read
before committing. The committer's own e-mail address is read from git's configuration, so this file
names nobody. Three files name the markers on purpose, as the caution that tells a session what
to scan for; a marker in one of them is listed as known and does not fail the scan. A key or an
account detail fails it anywhere. Two paths must never be staged at all and fail the scan by name.
"""
import re
import subprocess
import sys

REPO = '/Users/jmagady/dev2/vsdd-factory'
MARKERS = re.compile(r'tmux-cli|Fast Node Manager', re.I)
NAMES_THE_MARKERS = {'rewrite/STATE.md', 'rewrite/LOG.md', 'rewrite/tools/scan_staged.py'}
SECRETS = re.compile(
    r'sk-ant-[A-Za-z0-9_-]{8}|tvly-[A-Za-z0-9]{8}|pplx-[A-Za-z0-9]{8}|ghp_[A-Za-z0-9]{20}|github_pat_[A-Za-z0-9_]{20}'
    r'|gho_[A-Za-z0-9]{20}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10}|-----BEGIN [A-Z ]*PRIVATE KEY-----'
    r'|"(?:accessToken|refreshToken|accountUuid|organizationUuid|emailAddress|oauthAccount|userID)"\s*:'
    r'|credential_expires_at"\s*:|ANTHROPIC_API_KEY=[^\s$"\']{8}|Bearer [A-Za-z0-9_.-]{20}'
    , re.I)
NEVER = ('.mcp.json', 'rewrite/spike/probes-round-3/logs/r9a-result.json', 'rewrite/spike/probes-round-3/logs/r9b-result.json')


def git(*args: str) -> bytes:
    return subprocess.run(['git', '-C', REPO, *args], capture_output=True, check=True).stdout


def personal() -> re.Pattern | None:
    """The committer's own e-mail address, its domain and its local part, read from git's configuration
    at run time so that this file names nobody."""
    parts = []
    for key in ('user.email',):
        value = subprocess.run(['git', '-C', REPO, 'config', key], capture_output=True, text=True).stdout.strip()
        if '@' in value:
            local, domain = value.split('@', 1)
            parts += [re.escape(value), re.escape(local)]
            if not domain.endswith(('github.com', 'gmail.com')):
                parts.append(r'[A-Za-z0-9._%+-]+@' + re.escape(domain))
    return re.compile('|'.join(parts), re.I) if parts else None


def main() -> int:
    tree = '--tree' in sys.argv[1:]
    own = personal()
    if tree:
        lines = git('status', '--short', '--untracked-files=all', '-z', '--', 'rewrite', 'next').split(b'\0')
        names = [l[3:].decode() for l in lines if l and not l.startswith(b' D') and not l.startswith(b'D ')]
    else:
        names = [n.decode() for n in git('diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z').split(b'\0') if n]
    bad = 0
    known = 0
    for name in names:
        if name in NEVER or name.endswith('/.mcp.json'):
            print(f'NEVER STAGE  {name}')
            bad += 1
            continue
        try:
            data = (open(f'{REPO}/{name}', 'rb').read() if tree else git('show', f':{name}'))
        except (OSError, subprocess.CalledProcessError):
            continue
        text = data.decode('utf-8', errors='replace')
        for m in SECRETS.finditer(text):
            line = text.count('\n', 0, m.start()) + 1
            print(f'SECRET  {name}:{line}  {m.group(0)[:12]}...')
            bad += 1
        for m in (own.finditer(text) if own else ()):
            line = text.count('\n', 0, m.start()) + 1
            print(f'PERSONAL  {name}:{line}  the committer\'s address or its local part')
            bad += 1
        hits = len(MARKERS.findall(text))
        if hits and name in NAMES_THE_MARKERS:
            known += hits
        elif hits:
            print(f'MARKER  {name}  {hits} hit(s)')
            bad += 1
    print(f'scanned {len(names)} file(s): {bad} to read, {known} known mention(s) of the markers')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
