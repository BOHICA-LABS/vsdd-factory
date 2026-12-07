"""test_slot.py [--slots N] [--name TEXT] -- <command> [<argument> ...]

A queue for long test lines on one machine. The widening runs many units at once, each with a pytest line of
its own; when all of them run together the machine is oversubscribed many times over, every line takes hours
and tests with a time bound fail for the load alone. This tool lets only a few lines run at a time: it waits
for a free slot, runs the command with the slot held, and returns the command's own exit status.

    cd <worktree>/next && python3 -B <main checkout>/rewrite/tools/test_slot.py -- \\
        uv run --no-sync python -B -m pytest -q -p no:cacheprovider <targets>

A slot is an exclusive lock on a file under the units root (.slots/slot-<i>.lock); the lock goes when this
process ends, however it ends. Slots are given FIRST COME, FIRST SERVED: a line that waits writes a ticket
(.slots/queue/<its arrival in nanoseconds>-<its process id>) and takes a slot only while its ticket is the
oldest of a living process; before 2026-12-03 a free slot went to whichever waiter polled first, and on a full
queue a line waited three hours while later lines ran. A ticket whose process is gone is removed by the next
waiter that sees it. The number of slots is --slots, else the number in .slots/limit, else 6. While
it waits it prints one line a minute to standard error, so a caller that watches its output sees it alive. The
command runs in the caller's working directory with the caller's environment; nothing else is changed.

ON LINUX THE COMMAND RUNS WITH THE PERSON'S REAL gh COVERED (since 2026-12-03): where bwrap stands and a
program file gh stands at a usual place (/usr/bin/gh on the worker, where the person is signed in), the command
is started under bwrap with the whole tree bound as it is and each such gh covered by a file that cannot be
executed. A test that builds its own PATH of /usr/bin:/bin then meets 'permission denied' and not the real
host: on a tree older than the round ci-tool-path one test of the delivery asked GitHub with the person's
login. A double, which is a script of the tree, is not touched. TEST_SLOT_SHIELD=0 turns it off; where bwrap
or such a gh is missing nothing is done. The command also ends when this process is killed.
THE PERSON'S REAL claude IS COVERED THE SAME WAY (since 2026-12-04, ORCH-417): a program file claude at a usual place
(~/.local/bin/claude on the worker, where the person is signed in) cannot be executed by a test line. Eight times on
that day a test of the proofs' driver, called with no stand-in, started a real session on the person's login, which
wrote under the person's configuration. A stand-in, which is a script of the tree, is not touched.

Standard library only. It starts no session and reaches no network."""
import fcntl
import os
import shutil
import signal
import subprocess
import sys
import time

ROOT = os.environ.get('TEST_SLOT_DIR', '/Users/jmagady/dev2/vsdd-factory-units/.slots')
DEFAULT = 6


def limit(given):
    if given:
        return given
    try:
        number = int(open(os.path.join(ROOT, 'limit')).read().split()[0])
        return number if number >= 1 else DEFAULT
    except (OSError, ValueError, IndexError):
        return DEFAULT


def take(slots):
    """The open file of a free slot, locked, or None."""
    for index in range(1, slots + 1):
        handle = open(os.path.join(ROOT, f'slot-{index}.lock'), 'a+')
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            continue
        return index, handle
    return None


def ticket():
    """This process's ticket in the queue: a file named by its arrival and its process id."""
    folder = os.path.join(ROOT, 'queue')
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f'{time.time_ns():020d}-{os.getpid()}')
    open(path, 'x').close()
    return path


def first_in_line(mine):
    """True while no older ticket of a living process stands in the queue; a dead process's ticket is removed."""
    folder = os.path.dirname(mine)
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return True
    for entry in names:
        if entry == os.path.basename(mine):
            return True
        try:
            os.kill(int(entry.rsplit('-', 1)[1]), 0)
        except (ProcessLookupError, ValueError, IndexError):
            try:
                os.unlink(os.path.join(folder, entry))
            except OSError:
                pass
            continue
        except PermissionError:
            pass  # a living process of another account
        return False
    return True  # this process's own ticket is gone: do not wait for ever on that


REAL_GH = ('/usr/bin/gh', '/usr/local/bin/gh', '/snap/bin/gh', '/home/linuxbrew/.linuxbrew/bin/gh')
REAL_CLAUDE = (os.path.expanduser('~/.local/bin/claude'), '/usr/local/bin/claude', '/usr/bin/claude',
               '/opt/homebrew/bin/claude')
COVERS = (('no-gh', 'the real gh is not started by a test line (rewrite/tools/test_slot.py)\n', REAL_GH),
          ('no-claude', 'the real claude is not started by a test line (rewrite/tools/test_slot.py): a test passes '
                        'a stand-in\n', REAL_CLAUDE))


NO_BUS = 'unix:path=/nonexistent/a-test-line-reaches-no-user-bus'


def line_environment():
    """The caller's environment for the line, with THE USER'S SESSION BUS OUT OF REACH (since 2026-12-07): a tmux that a
    test starts asks the user's systemd manager over that bus for a control group of its own for every pane; each such
    group's end makes the kernel move the files its processes wrote, and while those moves are pending every start of a
    sandbox on the worker waits (measured on 2026-12-07: five windows of up to sixteen minutes in which no test line
    started; the director read a pane group's end at the start of one). With the address naming a socket that is not
    there the pane stays in the line's own group (measured: tmux 3.4). TEST_SLOT_BUS=1 keeps the caller's address."""
    if os.environ.get('TEST_SLOT_BUS') == '1':
        return None
    return dict(os.environ, DBUS_SESSION_BUS_ADDRESS=NO_BUS)


def shielded(command):
    """The command, behind bwrap with every real gh and every real claude covered, or the command itself where
    that cannot be done."""
    if not sys.platform.startswith('linux') or os.environ.get('TEST_SLOT_SHIELD') == '0':
        return command
    bwrap = shutil.which('bwrap')
    if not bwrap:
        return command
    binds = []
    for name, text, places in COVERS:
        found = []
        for place in places:
            try:
                with open(place, 'rb') as handle:
                    if handle.read(4) == b'\x7fELF':
                        # a link is not bound over (bwrap cannot make a file at a link's place): its target is
                        found += ([] if os.path.islink(place) else [place]) + [os.path.realpath(place)]
            except OSError:
                continue
        if not found:
            continue
        cover = os.path.join(ROOT, name)
        if not os.path.exists(cover):
            with open(cover, 'w') as handle:
                handle.write(text)
            os.chmod(cover, 0o444)
        for place in dict.fromkeys(found):
            binds += ['--ro-bind', cover, place]
    if not binds:
        return command
    return [bwrap, '--die-with-parent', '--dev-bind', '/', '/'] + binds + ['--'] + command


def main(argv):
    given, name = 0, ''
    while argv and argv[0] != '--':
        if argv[0] == '--slots' and len(argv) > 1 and argv[1].isdigit() and int(argv[1]) >= 1:
            given, argv = int(argv[1]), argv[2:]
        elif argv[0] == '--name' and len(argv) > 1:
            name, argv = argv[1], argv[2:]
        else:
            print(__doc__.split('\n\n')[0], file=sys.stderr)
            return 2
    command = argv[1:]
    if not command:
        print('test_slot.py: no command after --', file=sys.stderr)
        return 2
    os.makedirs(ROOT, exist_ok=True)
    began = time.time()
    told = 0.0
    pause = float(os.environ.get('TEST_SLOT_POLL', '5'))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # so that a stopped waiter takes its ticket with it
    mine = ticket()
    try:
        while True:
            held = take(limit(given)) if first_in_line(mine) else None
            if held:
                break
            if time.time() - told >= 60:
                told = time.time()
                print(f'test_slot: waiting for a slot ({int(told - began)} s so far)', file=sys.stderr, flush=True)
            time.sleep(pause)
    finally:
        try:
            os.unlink(mine)
        except OSError:
            pass
    index, handle = held
    handle.seek(0)
    handle.truncate()
    handle.write(f'{os.getpid()} {time.strftime("%H:%M:%S")} {name or os.getcwd()}\n')
    handle.flush()
    print(f'test_slot: slot {index} taken after {int(time.time() - began)} s', file=sys.stderr, flush=True)
    try:
        return subprocess.call(shielded(command), env=line_environment())
    finally:
        handle.seek(0)
        handle.truncate()
        handle.close()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
