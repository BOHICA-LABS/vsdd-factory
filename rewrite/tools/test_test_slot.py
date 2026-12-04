"""The queue of test lines gives its slots first come, first served (test_slot.py). Standard library and pytest."""
import os
import subprocess
import sys
import time
from pathlib import Path

TOOL = Path(__file__).with_name('test_slot.py')


def start(root, out, label, hold):
    """One line through the queue: it appends its label to `out` when it gets the slot, then holds it."""
    code = f"import time,sys;open({str(out)!r},'a').write({label!r}+'\\n');time.sleep({hold})"
    env = dict(os.environ, TEST_SLOT_DIR=str(root), TEST_SLOT_POLL='0.2')
    return subprocess.Popen([sys.executable, '-B', str(TOOL), '--slots', '1', '--', sys.executable, '-c', code],
                            env=env, stderr=subprocess.DEVNULL)


def wait_for(predicate, seconds=120):
    end = time.time() + seconds
    while time.time() < end:
        if predicate():
            return True
        time.sleep(0.2)
    return False


def tickets(root):
    folder = root / 'queue'
    return sorted(os.listdir(folder)) if folder.is_dir() else []


def test_slots_are_given_in_the_order_of_arrival(tmp_path):
    out = tmp_path / 'order.txt'
    out.write_text('')
    holder = start(tmp_path, out, 'holder', 6)
    assert wait_for(lambda: 'holder' in out.read_text())
    lines = []
    for label in ('first', 'second', 'third'):  # each arrives after the one before it stands in the queue
        before = len(tickets(tmp_path))
        lines.append(start(tmp_path, out, label, 0))
        assert wait_for(lambda: len(tickets(tmp_path)) == before + 1), label
    for line in [holder] + lines:
        assert line.wait(timeout=300) == 0
    assert out.read_text().split() == ['holder', 'first', 'second', 'third']
    assert tickets(tmp_path) == []


def test_a_dead_waiters_ticket_does_not_hold_the_queue(tmp_path):
    (tmp_path / 'queue').mkdir()
    (tmp_path / 'queue' / f'{0:020d}-999999999').write_text('')  # older than any, and of no living process
    out = tmp_path / 'order.txt'
    out.write_text('')
    line = start(tmp_path, out, 'alone', 0)
    assert line.wait(timeout=300) == 0
    assert out.read_text().split() == ['alone']
    assert tickets(tmp_path) == []


def test_a_stopped_waiter_takes_its_ticket_with_it(tmp_path):
    out = tmp_path / 'order.txt'
    out.write_text('')
    holder = start(tmp_path, out, 'holder', 8)
    assert wait_for(lambda: 'holder' in out.read_text())
    waiter = start(tmp_path, out, 'waiter', 0)
    assert wait_for(lambda: len(tickets(tmp_path)) == 1)
    waiter.terminate()
    assert waiter.wait(timeout=60) == 143
    assert tickets(tmp_path) == []
    assert holder.wait(timeout=300) == 0
    assert out.read_text().split() == ['holder']


def _real_gh():
    import shutil
    try:
        elf = open('/usr/bin/gh', 'rb').read(4) == b'\x7fELF'
    except OSError:
        elf = False
    return sys.platform.startswith('linux') and shutil.which('bwrap') and elf


def test_a_line_cannot_start_the_real_gh(tmp_path):
    """On a machine with bwrap and a real gh at /usr/bin/gh: a line through the queue cannot execute it, a script
    named gh on the line's own PATH still runs, and TEST_SLOT_SHIELD=0 leaves the command as it is."""
    import pytest
    if not _real_gh():
        pytest.skip('no bwrap or no program file at /usr/bin/gh on this machine')
    double = tmp_path / 'bin'
    double.mkdir()
    (double / 'gh').write_text('#!/bin/sh\necho double\n')
    (double / 'gh').chmod(0o755)
    env = dict(os.environ, TEST_SLOT_DIR=str(tmp_path / 'slots'), TEST_SLOT_POLL='0.2')
    line = [sys.executable, '-B', str(TOOL), '--slots', '1', '--']
    real = subprocess.run(line + ['/usr/bin/gh', '--version'], env=env, capture_output=True, text=True)
    assert real.returncode != 0 and 'gh version' not in real.stdout
    scripted = subprocess.run(line + ['sh', '-c', f'PATH={double}:/usr/bin:/bin gh'], env=env, capture_output=True, text=True)
    assert scripted.returncode == 0 and scripted.stdout.strip() == 'double'
    built = subprocess.run(line + ['sh', '-c', 'PATH=/usr/bin:/bin gh --version'], env=env, capture_output=True, text=True)
    assert built.returncode != 0 and 'gh version' not in built.stdout
    off = subprocess.run(line + ['/usr/bin/gh', '--version'], env=dict(env, TEST_SLOT_SHIELD='0'), capture_output=True, text=True)
    assert off.returncode == 0 and 'gh version' in off.stdout


def test_a_line_cannot_start_the_real_claude(tmp_path):
    """ORCH-417: on a machine with bwrap and a real claude at ~/.local/bin/claude a line through the queue cannot
    execute it, by its own path or by a PATH that holds its folder; a stand-in script named claude still runs; and
    TEST_SLOT_SHIELD=0 leaves the command as it is (only the program's --version is asked: no session starts)."""
    import shutil
    import pytest
    real = os.path.expanduser('~/.local/bin/claude')
    try:
        with open(real, 'rb') as handle:
            elf = handle.read(4) == b'\x7fELF'
    except OSError:
        elf = False
    if not (sys.platform.startswith('linux') and shutil.which('bwrap') and elf):
        pytest.skip('no bwrap or no program file at ~/.local/bin/claude on this machine')
    double = tmp_path / 'bin'
    double.mkdir()
    (double / 'claude').write_text('#!/bin/sh\necho stand-in\n')
    (double / 'claude').chmod(0o755)
    env = dict(os.environ, TEST_SLOT_DIR=str(tmp_path / 'slots'), TEST_SLOT_POLL='0.2')
    line = [sys.executable, '-B', str(TOOL), '--slots', '1', '--']
    direct = subprocess.run(line + [real, '--version'], env=env, capture_output=True, text=True)
    assert direct.returncode != 0 and 'Claude Code' not in direct.stdout
    by_path = subprocess.run(line + ['sh', '-c', f'PATH={os.path.dirname(real)}:/usr/bin:/bin claude --version'],
                             env=env, capture_output=True, text=True)
    assert by_path.returncode != 0 and 'Claude Code' not in by_path.stdout
    scripted = subprocess.run(line + ['sh', '-c', f'PATH={double}:/usr/bin:/bin claude'], env=env,
                              capture_output=True, text=True)
    assert scripted.returncode == 0 and scripted.stdout.strip() == 'stand-in'
    off = subprocess.run(line + [real, '--version'], env=dict(env, TEST_SLOT_SHIELD='0'), capture_output=True,
                         text=True)
    assert off.returncode == 0 and off.stdout.strip()
