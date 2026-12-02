"""test_slot.py [--slots N] [--name TEXT] -- <command> [<argument> ...]

A queue for long test lines on one machine. The widening runs many units at once, each with a pytest line of
its own; when all of them run together the machine is oversubscribed many times over, every line takes hours
and tests with a time bound fail for the load alone. This tool lets only a few lines run at a time: it waits
for a free slot, runs the command with the slot held, and returns the command's own exit status.

    cd <worktree>/next && python3 -B <main checkout>/rewrite/tools/test_slot.py -- \\
        uv run --no-sync python -B -m pytest -q -p no:cacheprovider <targets>

A slot is an exclusive lock on a file under the units root (.slots/slot-<i>.lock); the lock goes when this
process ends, however it ends. The number of slots is --slots, else the number in .slots/limit, else 6. While
it waits it prints one line a minute to standard error, so a caller that watches its output sees it alive. The
command runs in the caller's working directory with the caller's environment; nothing else is changed.

Standard library only. It starts no session and reaches no network."""
import fcntl
import os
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
    while True:
        held = take(limit(given))
        if held:
            break
        if time.time() - told >= 60:
            told = time.time()
            print(f'test_slot: waiting for a slot ({int(told - began)} s so far)', file=sys.stderr, flush=True)
        time.sleep(5)
    index, handle = held
    handle.seek(0)
    handle.truncate()
    handle.write(f'{os.getpid()} {time.strftime("%H:%M:%S")} {name or os.getcwd()}\n')
    handle.flush()
    print(f'test_slot: slot {index} taken after {int(time.time() - began)} s', file=sys.stderr, flush=True)
    try:
        return subprocess.call(command)
    finally:
        handle.seek(0)
        handle.truncate()
        handle.close()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
