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
or such a gh is missing nothing is done. The command also ends when this process is killed, and when this process is
stopped by a terminate signal or an interrupt the command's whole tree is ended with it (end_line).
THE PERSON'S REAL claude IS COVERED THE SAME WAY (since 2026-12-04, ORCH-417): a program file claude at a usual place
(~/.local/bin/claude on the worker, where the person is signed in) cannot be executed by a test line. Eight times on
that day a test of the proofs' driver, called with no stand-in, started a real session on the person's login, which
wrote under the person's configuration. A stand-in, which is a script of the tree, is not touched.

THE LINE'S TEMP FOLDER STANDS IN MEMORY (since 2026-12-07; memory_folder() says where and when not): what a line
writes under its temp folder never reaches the disk and is gone at the line's end. TEST_SLOT_RAM=0 turns it off.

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

RAM_BYTES = int(os.environ.get('TEST_SLOT_RAM_BYTES', str(8 << 30)))  # the most one line's folder in memory may hold
RAM_NEEDS_KB = 64 << 20   # MemAvailable below this at the line's start: the line stays on the disk
RAM_SHMEM_KB = 64 << 20   # Shmem above this at the line's start: the line stays on the disk


def meminfo():
    figures = {}
    try:
        with open('/proc/meminfo') as handle:
            for line in handle:
                name, _, rest = line.partition(':')
                figures[name] = int(rest.split()[0])
    except (OSError, ValueError, IndexError):
        return {}
    return figures


def memory_folder():
    """WHERE THE LINE'S TEMP FOLDER STANDS IN MEMORY (since 2026-12-07), as (folder, made here), or None for the disk.
    The worker's root file system has a journal of 64 MiB and discards every removed block; some thirty test lines at
    a time, each making and removing thousands of small files under its temp folder, kept gigabytes unwritten, and
    whenever a container's file system was unmounted meanwhile every start and end of a sandbox on the worker waited
    until all of it was written (windows of up to sixteen minutes in which no test line started). A whole suite with its
    temp root on a file system in memory of its own read the plain suite's counts to the test (17,569 passed, 51
    skipped, 6 xfailed). So the line's temp folder is a file system in memory of its own, gone with the line:
      - TMPDIR an own folder under /tmp/ that is spelled through no link, stands on /tmp's device and HOLDS NOTHING,
        or nothing but what an earlier pytest left there (entries named pytest-of-*) while this process is not itself
        inside a pytest test (PYTEST_CURRENT_TEST unset: a running pytest's own temp folder is never covered):
        the file system in memory is mounted over it for the line (the folder on the disk is as it was at the line's
        end, so the caller's next line stands in memory too);
      - anything else (TMPDIR unset or /tmp itself: a test's cells may depend on the temp folder's name, and a trial
        collected four tests more with a folder of the tool's own; a folder that holds anything, the temp folder of
        a pytest that is running among them; a path through a link as the linked-temp leg sets it; another device;
        a folder outside /tmp/) is left exactly as it is, on the disk. SO A CALLER THAT WANTS ITS LINE IN MEMORY
        SETS TMPDIR TO AN EMPTY FOLDER OF ITS OWN UNDER /tmp/; the line's environment is the caller's, unchanged.
    WHAT THE LINE WRITES UNDER ITS TEMP FOLDER IS GONE AT ITS END (a failed test's tmp_path among it): TEST_SLOT_RAM=0
    keeps the line on the disk. It also stays on the disk where bwrap is missing, where less than 64 GiB of memory is
    available or more than 64 GiB stand in memory file systems already. One line holds at most TEST_SLOT_RAM_BYTES
    (8 GiB); a line that needs more is run with TEST_SLOT_RAM=0."""
    if not sys.platform.startswith('linux') or os.environ.get('TEST_SLOT_RAM') == '0' or not shutil.which('bwrap'):
        return None
    figures = meminfo()
    if figures.get('MemAvailable', 0) < RAM_NEEDS_KB or figures.get('Shmem', RAM_SHMEM_KB + 1) > RAM_SHMEM_KB:
        return None
    given = os.environ.get('TMPDIR', '')
    try:
        if not given:
            return None
        folder = os.path.normpath(given)
        if not folder.startswith('/tmp/') or os.path.realpath(folder) != folder or os.path.islink(folder):
            return None
        state = os.stat(folder)
        if not os.path.isdir(folder) or state.st_uid != os.getuid() or state.st_dev != os.stat('/tmp').st_dev:
            return None
        entries = os.listdir(folder)
        if entries and ('PYTEST_CURRENT_TEST' in os.environ or any(not e.startswith('pytest-of-') for e in entries)):
            return None
        return folder, False
    except OSError:
        return None


NO_BUS = 'unix:path=/nonexistent/a-test-line-reaches-no-user-bus'


def line_environment(memory=None):
    """The caller's environment for the line, with THE USER'S SESSION BUS OUT OF REACH (since 2026-12-07): a tmux that a
    test starts asks the user's systemd manager over that bus for a control group of its own for every pane; each such
    group's end makes the kernel move the files its processes wrote, and while those moves are pending every start of a
    sandbox on the worker waits (measured on 2026-12-07: five windows of up to sixteen minutes in which no test line
    started; the director read a pane group's end at the start of one). With the address naming a socket that is not
    there the pane stays in the line's own group (measured: tmux 3.4). TEST_SLOT_BUS=1 keeps the caller's address.
    The line's TMPDIR is the caller's own, unchanged."""
    environment = dict(os.environ)
    if os.environ.get('TEST_SLOT_BUS') != '1':
        environment['DBUS_SESSION_BUS_ADDRESS'] = NO_BUS
    if memory and memory[1]:
        environment['TMPDIR'] = memory[0]
    return environment


def shielded(command, memory=None):
    """The command, behind bwrap with every real gh and every real claude covered and, where memory_folder() named
    one, the line's temp folder as a file system in memory of its own; or the command itself where neither can be done."""
    if not sys.platform.startswith('linux'):
        return command
    bwrap = shutil.which('bwrap')
    if not bwrap:
        return command
    ram = ['--size', str(RAM_BYTES), '--tmpfs', memory[0]] if memory else []
    binds = []
    for name, text, places in (() if os.environ.get('TEST_SLOT_SHIELD') == '0' else COVERS):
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
    if not binds and not ram:
        return command
    return [bwrap, '--die-with-parent', '--dev-bind', '/', '/'] + binds + ram + ['--'] + command


def _stat_of(pid):
    """(parent's id, start time) of a process, read from /proc; raises OSError where it is gone."""
    with open(f'/proc/{pid}/stat') as handle:
        rest = handle.read()
    rest = rest[rest.rindex(')') + 2:].split()
    return int(rest[1]), rest[19]


def line_tree(root):
    """The line's processes: the command and every living descendant of it, each as (id, start time), read from
    /proc BEFORE anything is signalled (a child whose parent has died can no longer be found through it)."""
    children = {}
    try:
        entries = [entry for entry in os.listdir('/proc') if entry.isdigit()]
    except OSError:
        return []
    for entry in entries:
        try:
            parent, began = _stat_of(int(entry))
        except (OSError, ValueError, IndexError):
            continue
        children.setdefault(parent, []).append((int(entry), began))
    try:
        tree, todo = [(root, _stat_of(root)[1])], [root]
    except (OSError, ValueError, IndexError):
        return []
    while todo:
        for pid, began in children.get(todo.pop(), []):
            tree.append((pid, began))
            todo.append(pid)
    return tree


def end_line(child):
    """THE LINE ENDS WITH THIS PROCESS (since 2026-12-07, ORCH-1214): when the queue's process is stopped while the
    command runs, the command's whole tree is ended, not its first process alone. Before, the sandbox ended its own
    child (uv) and the pytest under that ran on for minutes outside the queue, in a slot the queue counted as free
    (three reports met it). Each process is held by a handle, its start time is read again before the signal, and
    nothing is sent where it differs; never an id of 1 or less, never this process; a terminate signal first, the
    kill signal to what still stands three seconds later. Where /proc or handles are missing only the command itself
    is ended, as before."""
    held = []
    for pid, began in line_tree(child.pid):
        if pid <= 1 or pid == os.getpid():
            continue
        try:
            handle = os.pidfd_open(pid)
        except (OSError, AttributeError):
            continue
        try:
            if _stat_of(pid)[1] != began:
                os.close(handle)
                continue
            signal.pidfd_send_signal(handle, signal.SIGTERM)
            held.append(handle)
        except (OSError, ValueError, IndexError, AttributeError):
            os.close(handle)
    if not held:
        child.kill()
    try:
        child.wait(timeout=3)
    except subprocess.TimeoutExpired:
        pass
    for handle in held:
        try:
            signal.pidfd_send_signal(handle, signal.SIGKILL)
        except (OSError, AttributeError):
            pass
        os.close(handle)
    try:
        child.wait(timeout=5)
    except subprocess.TimeoutExpired:
        child.kill()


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
    memory = memory_folder()
    if memory:
        print(f'test_slot: the line\'s temp folder stands in memory at {memory[0]}: what the line writes there is gone '
              f'at its end (TEST_SLOT_RAM=0 keeps it on the disk)', file=sys.stderr, flush=True)
    try:
        child = subprocess.Popen(shielded(command, memory), env=line_environment(memory))
        try:
            return child.wait()
        except BaseException:   # the queue's process is being stopped (a terminate signal, an interrupt)
            end_line(child)
            raise
    finally:
        if memory and memory[1]:
            try:
                os.rmdir(memory[0])
            except OSError:
                pass
        handle.seek(0)
        handle.truncate()
        handle.close()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
