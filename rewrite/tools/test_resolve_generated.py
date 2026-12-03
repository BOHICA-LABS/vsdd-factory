"""The sync tool's resolver joins an additive TOML file of rows by whole rows (resolve_generated.py; ORCH-180).
Standard library and pytest. Each test makes a small repository, stops a rebase on the file and runs the tool."""
import subprocess
import sys
import tomllib
from pathlib import Path

TOOL = Path(__file__).with_name('resolve_generated.py')
CORPUS = 'cases/corpus.toml'
HEAD = '# The corpus. One row a command.\n#\n# Form of a row: name, command, where, caller.\n\n'


def row(name, command, table='entry', comment=''):
    above = f'# {comment}\n' if comment else ''
    return f'{above}[[{table}]]\nname = "{name}"\ncommand = "{command}"\nwhere = "root"\ncaller = ""\n'


def git(repo, *args, check=True):
    return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false',
                           '-C', str(repo), *args], capture_output=True, text=True, check=check)


def stopped_rebase(tmp_path, base, trunk, unit, path=CORPUS):
    """A repository whose branch `unit` is being rebased onto `trunk` and has stopped on `path`."""
    repo = tmp_path / 'repo'
    (repo / Path(path).parent).mkdir(parents=True)
    git(repo, 'init', '-q', '-b', 'trunk')
    for branch, text in (('trunk', base), ('trunk', trunk), ('unit', unit)):
        if branch == 'unit':
            git(repo, 'checkout', '-q', '-b', 'unit', 'HEAD~1')
        (repo / path).write_text(text)
        git(repo, 'add', '-A')
        git(repo, 'commit', '-q', '-m', f'{branch}: a version')
    assert git(repo, 'rebase', 'trunk', check=False).returncode != 0, 'the rebase was expected to stop'
    return repo


def resolve(repo, path=CORPUS):
    return subprocess.run([sys.executable, '-B', str(TOOL), '--additive', path], cwd=repo, capture_output=True, text=True)


def names(text, table='entry'):
    return [r['name'] for r in tomllib.loads(text)[table]]


def test_rows_added_by_both_sides_at_one_place_stay_whole(tmp_path):
    base = HEAD + row('a', 'git status') + '\n' + row('z', 'ls')
    trunk = base + '\n' + '\n'.join(row(f't{i}', f'trunk {i}', comment=f'the trunk, row {i}') for i in range(6))
    unit = base + '\n' + '\n'.join(row(f'u{i}', f'unit {i}', comment=f'the unit, row {i}') for i in range(4))
    repo = stopped_rebase(tmp_path, base, trunk, unit)
    done = resolve(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    assert 'joined by whole rows' in done.stdout and '4 added by the unit' in done.stdout
    text = (repo / CORPUS).read_text()
    assert names(text) == ['a', 'z'] + [f't{i}' for i in range(6)] + [f'u{i}' for i in range(4)]
    assert text.startswith(trunk.rstrip('\n')), 'the trunk text stands whole and first'
    assert '# the unit, row 3\n[[entry]]\nname = "u3"' in text, 'a row keeps the comment above it'
    assert git(repo, 'diff', '--name-only', '--diff-filter=U').stdout == '', 'the file is staged as resolved'


def more(side, count=3):
    return '\n'.join(row(f'{side}{i}', f'{side} {i}') for i in range(count))


def test_a_row_the_unit_alone_changed_takes_the_units_text(tmp_path):
    base = HEAD + row('a', 'git status') + '\n' + row('m', 'pwd') + '\n' + row('z', 'ls')
    trunk = base + '\n' + more('t')
    unit = base.replace('command = "git status"', 'command = "git status --short"') + '\n' + more('u')
    repo = stopped_rebase(tmp_path, base, trunk, unit)
    done = resolve(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    assert '1 changed and 0 removed by the unit alone' in done.stdout
    rows = {r['name']: r['command'] for r in tomllib.loads((repo / CORPUS).read_text())['entry']}
    assert rows['a'] == 'git status --short' and list(rows) == ['a', 'm', 'z', 't0', 't1', 't2', 'u0', 'u1', 'u2']


def test_a_section_heading_goes_with_the_rows_below_it(tmp_path):
    # measured on 2026-12-03: both sides added, after the last row, a heading, a blank line and commented rows
    base = HEAD + row('a', 'git status') + '\n' + row('z', 'ls')
    trunk = base + '\n# --- the trunk\'s section ---\n\n# what the rows of the trunk are\n# in two lines\n\n' + more('t')
    unit = base + '\n# --- the unit\'s section ---\n\n# what the rows of the unit are\n\n' + more('u')
    repo = stopped_rebase(tmp_path, base, trunk, unit)
    done = resolve(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    text = (repo / CORPUS).read_text()
    assert names(text) == ['a', 'z', 't0', 't1', 't2', 'u0', 'u1', 'u2']
    assert text.startswith(trunk.rstrip('\n'))
    assert text.count("# --- the unit's section ---\n\n# what the rows of the unit are\n\n[[entry]]\nname = \"u0\"") == 1


def test_one_row_added_by_both_sides_with_one_text_stands_once(tmp_path):
    base = HEAD + row('a', 'git status')
    trunk = base + '\n' + row('same', 'both') + '\n' + row('t', 'trunk')
    unit = base + '\n' + row('same', 'both') + '\n' + row('u', 'unit')
    repo = stopped_rebase(tmp_path, base, trunk, unit)
    done = resolve(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    assert names((repo / CORPUS).read_text()) == ['a', 'same', 't', 'u']


def test_rows_of_two_tables_are_told_apart(tmp_path):
    base = HEAD + row('a', 'git status') + '\n' + row('a', 'blocked', table='corpus_block')
    trunk = base + '\n' + row('t', 'trunk') + '\n' + row('t', 'blocked too', table='corpus_block')
    unit = base + '\n' + row('u', 'unit') + '\n' + row('u', 'blocked as well', table='corpus_block')
    repo = stopped_rebase(tmp_path, base, trunk, unit)
    done = resolve(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    text = (repo / CORPUS).read_text()
    assert names(text) == ['a', 't', 'u'] and names(text, 'corpus_block') == ['a', 't', 'u']


def test_a_row_both_sides_changed_in_two_ways_is_left_as_a_conflict(tmp_path):
    base = HEAD + row('a', 'git status') + '\n' + row('z', 'ls')
    trunk = base.replace('command = "ls"', 'command = "ls -1"')
    unit = base.replace('command = "ls"', 'command = "ls -la"')
    repo = stopped_rebase(tmp_path, base, trunk, unit)
    done = resolve(repo)
    assert done.returncode == 1 and 'CONFLICT' in done.stdout and 'both sides changed the row' in done.stdout, done.stdout
    assert git(repo, 'diff', '--name-only', '--diff-filter=U').stdout.strip() == CORPUS, 'nothing was staged'


def test_a_row_the_unit_alone_removed_is_removed(tmp_path):
    base = HEAD + row('a', 'git status') + '\n' + row('m', 'pwd') + '\n' + row('z', 'ls')
    trunk = base + '\n' + more('t')
    unit = HEAD + row('a', 'git status') + '\n' + row('z', 'ls') + '\n' + more('u')
    repo = stopped_rebase(tmp_path, base, trunk, unit)
    done = resolve(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    text = (repo / CORPUS).read_text()
    assert names(text) == ['a', 'z', 't0', 't1', 't2', 'u0', 'u1', 'u2'] and '\n\n\n' not in text


def test_a_row_the_unit_removed_and_the_trunk_changed_is_left_as_a_conflict(tmp_path):
    base = HEAD + row('a', 'git status') + '\n' + row('m', 'pwd') + '\n' + row('z', 'ls')
    trunk = base.replace('command = "pwd"', 'command = "pwd -P"') + '\n' + more('t')
    unit = HEAD + row('a', 'git status') + '\n' + row('z', 'ls') + '\n' + more('u')
    repo = stopped_rebase(tmp_path, base, trunk, unit)
    done = resolve(repo)
    assert done.returncode == 1 and 'which the trunk changed' in done.stdout, done.stdout
    assert CORPUS in git(repo, 'diff', '--name-only', '--diff-filter=U').stdout, 'nothing was staged'


def test_an_additive_file_that_is_no_file_of_rows_is_joined_by_lines_as_before(tmp_path):
    path = 'py/registry.py'
    base = 'RULES = [\n    "a",\n]\n'
    trunk = 'RULES = [\n    "a",\n    "trunk-1",\n    "trunk-2",\n]\n'
    unit = 'RULES = [\n    "a",\n    "unit-1",\n]\n'
    repo = stopped_rebase(tmp_path, base, trunk, unit, path)
    done = resolve(repo, path)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "the rows of both sides kept whole, trunk's first" in done.stdout
    assert (repo / path).read_text() == 'RULES = [\n    "a",\n    "trunk-1",\n    "trunk-2",\n    "unit-1",\n]\n'
