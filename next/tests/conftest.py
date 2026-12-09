"""Suite-wide fixtures.

Bytecode: the tests import the shipped package in place, and the plugin tree
must stay free of generated files (tools/check.py enforces that), so this
file turns bytecode writing off before any ``vsdd`` import. A child that is
a new interpreter, a spawn child of multiprocessing among them, takes the
run-time switch from nowhere; the variable ``PYTHONDONTWRITEBYTECODE``
reaches it through the environment (ORCH-73).

Cache folder (ORCH-19): the real launcher keeps its bytecode under the
person's cache folder, in a tree that mirrors each source path, and every
temporary copy of the plugin is a new path, so a run of the tests would fill
it. pytest_configure points ``XDG_CACHE_HOME`` at a folder of the session's
own, so every child of the run -- one that starts the launcher through
tests/hooks/runner_helpers.py, and one that copies ``os.environ`` and
launches directly -- inherits a private cache. The session-finish hook then
fails the run when a test wrote under the real cache folder anyway. What it
measures is only what a write of this run could have produced (WR-lint-2):
the mirrored subtrees of this checkout's ``next/`` and of pytest's
temporary folder, each in its given and resolved spelling -- a write by
another process, another worktree's run or the person's own commands,
mirrors neither and fails nothing. A cache folder that cannot be measured
fails the run too. The session's own cache folder is removed at the finish
(WR-lint-C1-1): nothing of the run is left behind.

Git identity (CI-3): the suite's git is its own, and none of it is the
person's. pytest_configure makes one more folder of the session's own,
apart from the cache folder and the real cache root, writes a
``gitconfig`` file into it that holds ``user.name`` and ``user.email``,
and points ``GIT_CONFIG_GLOBAL`` at that file, with
``GIT_CONFIG_NOSYSTEM`` set, before any test runs: every git child of
the run that inherits the environment has an identity, and none reads
the person's configuration -- their signing key, their hooks path, their
default branch. An ambient ``GIT_CONFIG_GLOBAL`` of the person's is
replaced. No ``GIT_AUTHOR_*`` and no ``GIT_COMMITTER_*`` variable is
set: those would outrank a test's own arrangement of "no identity",
which still works -- a test that points ``GIT_CONFIG_GLOBAL`` at
``/dev/null`` or at an empty file replaces the session's file and keeps
its refusal. The values the two variables carried are recorded before
they are replaced, absence included, and put back at the finish, so a
copy of these hooks driven inside a run leaves the run's own arrangement
in force and the person's environment is left as it was found. The folder
is removed at the finish, beside the cache folder, so a run leaves
nothing behind. The session gitconfig names empty excludes and attributes
files of the session's own besides (ORCH-192): a scratch repository of the
run reads no ignore or attribute rule from outside itself, so the person's
global ignore file -- which holds ``.claude`` -- hides no file of a project
the run builds, and a test that adds its project's ``.claude`` needs no
forcing flag. The session gitconfig turns git's automatic background
maintenance and garbage collection off besides (ORCH-1283): a commit, a
fetch or the receiving side of a push in a scratch repository starts no
``git maintenance run --auto`` and no ``git gc --auto``, so no lock file of
a process the tests did not start appears in a git directory a test lists
before and after the product's call.

Origin refusals asserted (the riders of origin-refusals, decision D36): every
refusal of the three script-origin doors writes one ``origin.refused`` event
into the calling project's event log, under the test's own temporary folder. A
test that meets such a refusal must assert it: an autouse fixture reads the
test's project events at the teardown and fails a test whose project holds a
refusal event the test does not assert, and a test that asserts the refusal --
``[origin/`` in an answer, or the event itself -- takes the marker
``pytest.mark.origin_refused`` to say so. A test a later unit brings above
this one, meeting the origin refusal while asserting a refusal of its own,
then fails by itself instead of passing unseen.
"""

import _io
import builtins
import getpass
import io
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

NEXT = Path(__file__).resolve().parents[1]

_SESSION: dict = {}


def _cache_root(cache_home: str | None = None) -> Path:
    home = cache_home if cache_home is not None else os.environ.get("XDG_CACHE_HOME")
    base = Path(home) if home else Path.home() / ".cache"
    return base / "vsdd-factory" / "pycache"


def _temp_roots(config) -> list[Path]:
    """The folder whose mirror holds the temporary plugin copies this run
    makes (the very case ORCH-19 names): the given basetemp when one is,
    else the numbered basetemp of pytest's own factory -- the one the
    ``tmp_path`` fixtures reuse, so the measured root is the folder the
    run's temporary copies really live in. That factory hangs off
    ``config._tmp_path_factory``, a private name of the pinned pytest; it
    is read here and nowhere else, and an absent one (a run that has no
    tmpdir plugin) falls back to the pytest-of-<user> root, coarse but
    whole. A concurrent run reserves another number, so its leaks are not
    measured here: the verdict of a run is about the run."""
    basetemp = getattr(getattr(config, "option", None), "basetemp", None)
    if basetemp:
        return [Path(basetemp)]
    try:
        return [config._tmp_path_factory.getbasetemp()]
    except AttributeError:
        temproot = Path(os.environ.get("PYTEST_DEBUG_TEMPROOT") or tempfile.gettempdir())
        return [temproot / f"pytest-of-{getpass.getuser()}"]


def _measured_bases(config) -> list[Path]:
    """The source paths whose mirrors under the real cache are measured:
    this checkout's ``next/`` and pytest's temporary folder, in the given and
    the resolved spelling (macOS answers /var and means /private/var)."""
    bases = [NEXT, NEXT.resolve()]
    for temp in _temp_roots(config):
        bases.extend([temp, temp.resolve()])
    return list(dict.fromkeys(bases))


def _mirror(root: Path, base: Path) -> Path:
    """The place under ``root`` where bytecode of ``base``'s sources lands:
    the prefix joined with the absolute path, leading separator dropped."""
    return root.joinpath(*base.absolute().parts[1:])


def _raise(error: OSError) -> None:
    raise error


def _snapshot(roots) -> dict:
    """mtime and size of the files under the mirrored subtrees. Only the
    subtrees a write of this run could have produced are walked (WR-lint-2
    a): the walk costs what this run wrote, not what the cache holds. An
    entry that cannot be read raises: a cache folder that cannot be measured
    fails the run, loudly."""
    state: dict = {}
    for subtree in roots:
        if not subtree.is_dir():
            continue
        for dirpath, _dirnames, filenames in os.walk(subtree, onerror=_raise):
            for name in filenames:
                path = os.path.join(dirpath, name)
                stat = os.stat(path)
                state[path] = (stat.st_mtime_ns, stat.st_size)
    return state


@pytest.hookimpl(trylast=True)
def pytest_configure(config) -> None:
    """Record the real cache root, then point ``XDG_CACHE_HOME`` at a folder
    of the session's own, so every child inherits a private cache. The hook
    runs trylast so that pytest's own temporary factory already hangs off
    the config when the measurement reads it (WR-lint-2): no factory of the
    hook's own is built, so the session reserves no numbered basetemp
    besides the one the ``tmp_path`` fixtures use (WR-lint-C2-1)."""
    _SESSION["real_root"] = _cache_root()
    _SESSION["roots"] = tuple(
        _mirror(_SESSION["real_root"], base) for base in _measured_bases(config)
    )
    _SESSION["session"] = Path(tempfile.mkdtemp(prefix="vsdd-session-cache-"))
    os.environ["XDG_CACHE_HOME"] = str(_SESSION["session"])
    # The riders of origin-refusals (widen-origin-refusals-r3-C1-2): the
    # marker of the origin-refusal guard is registered here, so a test that
    # takes it raises no unknown-mark warning. A driver that passes no
    # config (the lint-cache tests call this hook directly) registers
    # nothing.
    add_marker = getattr(config, "addinivalue_line", None)
    if add_marker is not None:
        add_marker(
            "markers",
            "origin_refused: the test asserts the [origin/...] refusal it meets, "
            "and its project may hold an origin.refused event at the teardown",
        )
    # CI-3: the suite's git is its own -- an identity in a configuration file
    # of the session's, and none of the person's configuration. See the
    # docstring's git-identity paragraph.
    _SESSION["git_conf"] = Path(tempfile.mkdtemp(prefix="vsdd-tests-gitconf-"))
    conf_file = _SESSION["git_conf"] / "gitconfig"
    # ORCH-192: the session's excludes and attributes files are empty files
    # of the session's own, named by the session gitconfig's [core] section:
    # a scratch repository of the suite then reads no ignore or attribute
    # rule from outside itself (the person's global ignore file, which holds
    # ``.claude``, among them), and a test that adds its project's
    # ``.claude`` needs no forcing flag.
    excludes_file = _SESSION["git_conf"] / "excludes"
    excludes_file.touch()
    attributes_file = _SESSION["git_conf"] / "attributes"
    attributes_file.touch()
    # ORCH-1283: git's own background work writes into a scratch
    # repository's .git behind a commit, a fetch or the receiving side of
    # a push -- ``git maintenance run --auto`` with its
    # ``objects/maintenance.lock``, ``git gc --auto`` -- so the keys below
    # turn it off for every git child of the run: a test's listing of a
    # git directory then sees the product's writing alone. The first of
    # each pair stops the work itself; the autoDetach keys take out of the
    # background whatever task would still run, so it never runs behind a
    # test's back.
    conf_file.write_text(
        "[user]\n    name = vsdd tests\n    email = tests@example.invalid\n"
        "[maintenance]\n    auto = false\n    autoDetach = false\n"
        "[gc]\n    auto = 0\n    autoDetach = false\n"
        "[receive]\n    autogc = false\n"
        f"[core]\n    excludesFile = {excludes_file}\n"
        f"    attributesFile = {attributes_file}\n",
        encoding="utf-8")
    # CI-3 (ci-git-identity-C1-1): what the environment carried is recorded
    # before it is replaced, absence included, and pytest_sessionfinish puts
    # it back, so a copy of these hooks driven inside a run leaves the run's
    # own arrangement in force.
    _SESSION["git_env_before"] = {
        name: os.environ.get(name)
        for name in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM")
    }
    os.environ["GIT_CONFIG_GLOBAL"] = str(conf_file)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    # fix-hosted-15 (ORCH-1066): the suite-wide refusal of an entry whose
    # name is no UTF-8 stands from here to the session's finish (see the
    # section comment at the refusal's own).
    _SESSION["name_refusal_restore"] = _install_non_utf8_name_refusal()
    try:
        _SESSION["before"] = _snapshot(_SESSION["roots"])
        _SESSION["before_error"] = None
    except OSError as exc:
        _SESSION["before"] = {}
        _SESSION["before_error"] = exc


def pytest_sessionfinish(session, exitstatus) -> None:
    if _SESSION.get("real_root") is None:
        return
    # fix-hosted-15 (ORCH-1066): the entry-creating calls are put back, the
    # way the session's other arrangements of the environment are.
    restore_refusal = _SESSION.pop("name_refusal_restore", None)
    if restore_refusal is not None:
        restore_refusal()
    try:
        after = _snapshot(_SESSION.get("roots") or ())
        error = None
    except OSError as exc:
        error = exc
    before = _SESSION.get("before") or {}
    before_error = _SESSION.get("before_error")
    grew = {}
    if error is not None:
        print(f"\nFAIL cache-folder: the cache folder {_SESSION['real_root']} "
              f"cannot be measured: {error}")
    elif before_error is not None:
        print(f"\nFAIL cache-folder: the cache folder {_SESSION['real_root']} "
              f"could not be measured at the start: {before_error}")
    else:
        grew = {path: state for path, state in after.items() if before.get(path) != state}
        if grew:
            sample = sorted(grew)[:5]
            print(
                f"\nFAIL cache-folder: the run wrote {len(grew)} entrie(s) under the real cache "
                f"folder {_SESSION['real_root']} (ORCH-19): {sample}; start the launcher with an "
                "XDG_CACHE_HOME under the test's own temporary folder."
            )
    if grew or error is not None or before_error is not None:
        if exitstatus == 0:
            session.exitstatus = 1
    # WR-lint-C1-1: the session's own cache folder is removed, so a run
    # leaves nothing behind wherever its TMPDIR points.
    folder = _SESSION.pop("session", None)
    if folder is not None:
        shutil.rmtree(folder, ignore_errors=True)
    # CI-3: the session's git-configuration folder goes with it.
    conf_folder = _SESSION.pop("git_conf", None)
    if conf_folder is not None:
        shutil.rmtree(conf_folder, ignore_errors=True)
    # CI-3 (ci-git-identity-C1-1): then the git environment is put back as
    # it was found -- the variable popped where it was absent, else set to
    # what it was -- so the run's own file stays in force after a copy's
    # finish, and the person's environment is left as it was found.
    git_env = _SESSION.pop("git_env_before", None)
    if git_env is not None:
        for name, value in git_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


# ---------------------------------------------------------------------------
# The gate registry's standing (STACK-status-2).
#
# The gate modules register their measuring functions in
# ``gate_evidence._REGISTERED`` at import, and they import once a process:
# the first ``registered_gate`` call that misses a name imports them, and
# ``_GATES_LOADED`` then stops every later import. A test that installs a
# stand-in with ``register_gate`` and pops names in a ``finally`` therefore
# strips the real registrations for the rest of the process — invisible
# while the suite's order happens to run the gate tests first, wrong in
# every other order. One fixture stands over every test: it loads the gate
# modules, lends the test the registry and the loaded marks, and takes
# them back afterwards. A test that leaves a name a later lookup reads
# added, removed or replaced fails by itself, whatever runs after it. A
# stand-in is installed with
# ``monkeypatch.setitem(gate_evidence._REGISTERED, name, fn)`` — it puts
# back what was there, the real gate or nothing — and a test that needs a
# gate absent makes it absent with ``monkeypatch.delitem``. A name added
# that no gate ships and no lookup reads (nothing reads outside
# ``GATES``) is restored in silence; every removal and replacement fails,
# so a leak is never only repaired.


def _gate_registry_snapshot():
    """The gate-evidence module with its registry and loaded marks lent
    out, or ``None`` where the shipped package is not importable. Loading
    the gate modules costs one import a process; afterwards the call is a
    mark read and a small dict copy."""
    try:
        from vsdd.state import gate_evidence
    except ImportError:
        return None
    gate_evidence._ensure_gates_loaded()
    return (
        gate_evidence,
        dict(gate_evidence._REGISTERED),
        (gate_evidence._GATES_LOADED, gate_evidence._GATES_LOADING),
    )


def _gate_registry_judge(snapshot):
    """Take back what the test borrowed, and fail the test that left the
    registry changed under a name a later lookup can read, naming the
    names. The restore happens before the failure, so the next test starts
    from the snapshot whatever the verdict."""
    module, registry, marks = snapshot
    before, after = registry, module._REGISTERED
    installed = sorted(
        name for name in after if name not in before and name in module.GATES
    )
    removed = sorted(name for name in before if name not in after)
    replaced = sorted(
        name for name in before if name in after and after[name] is not before[name]
    )
    marks_now = (module._GATES_LOADED, module._GATES_LOADING)
    module._REGISTERED.clear()
    module._REGISTERED.update(before)
    module._GATES_LOADED, module._GATES_LOADING = marks
    charges = []
    if installed:
        charges.append("installed a stand-in gate over "
                       + ", ".join(repr(name) for name in installed))
    if removed:
        charges.append("removed " + ", ".join(repr(name) for name in removed))
    if replaced:
        charges.append("replaced " + ", ".join(repr(name) for name in replaced))
    if charges:
        pytest.fail(
            "the test left the gate registry changed (STACK-status-2): it "
            + "; ".join(charges)
            + " in vsdd.state.gate_evidence._REGISTERED"
            + ("" if marks_now == marks else ", and the loaded marks") + ". "
            "Install a stand-in with monkeypatch.setitem("
            "gate_evidence._REGISTERED, name, fn) and pop nothing; make a "
            "gate absent with monkeypatch.delitem.",
            pytrace=False,
        )


@pytest.fixture(autouse=True)
def gate_registry_standing():
    """Every test meets the gate registry as the gate modules left it and
    leaves it so (STACK-status-2): the modules are loaded once, the
    registry and the loaded marks are the test's to borrow, and a test
    that leaves a lookup's name changed fails by itself."""
    snapshot = _gate_registry_snapshot()
    yield
    if snapshot is not None:
        _gate_registry_judge(snapshot)


# ---------------------------------------------------------------------------
# The walls' tables binding (ORCH-486).
#
# Three modules of the shipped package bind ``vsdd.hooks.policy.tables`` by
# name at import -- ``from ..hooks.policy import tables`` in
# ``vsdd.hooks.paths``, ``vsdd.rules.read_walls`` and
# ``vsdd.rules.write_scopes`` -- and rules-bash's recursive-reader branch
# imports ``vsdd.rules.read_walls`` lazily. When no earlier test of the
# process has loaded the wall, that first import happens inside whatever
# window a test has opened around the function, and the fresh bindings keep
# the stand-in for the life of the process: monkeypatch restores the
# module's own attribute, never the copies. Two fixtures stand over every
# test. The loader binds the three modules once, before any test can put a
# stand-in in the function's place. The guard reads, after every test,
# every loaded module of the process, the ``sys.modules`` items: a stale
# copy can stand wherever a module imported the function by name, and a
# module outside the package may do that too. One that carries a name
# ``tables`` holding anything but a lawful bearer fails the test, by its
# own name, with the module named -- and the real function is put back
# before the failure, so one leaving test turns no later test red, the
# ruling ``_gate_registry_judge`` made above. Three bearers are lawful
# and spared: the policy function itself, a function of the ``vsdd``
# package's own, and a module's own ``def tables`` -- a module's
# definition under its own name is never a stale copy.


def _stale_tables_holders(real, pairs=None):
    """The ``(name, module)`` pairs whose module carries a name ``tables``
    that is a stale stand-in for ``real`` (ORCH-486): a callable that is
    neither ``real`` itself, nor a function of the ``vsdd`` package's own,
    nor the module's own definition -- one defined under the holder's own
    name, whose ``__module__`` is that name. ``vsdd.hooks.policy`` defines
    ``tables`` and ``vsdd.state.surveys`` has one of its own, so either is
    a lawful bearer of the name, and so is any module's own ``def tables``;
    a lambda of a test process is not. ``pairs`` defaults to every loaded
    module of the process, the ``sys.modules`` items keyed by name."""
    if pairs is None:
        pairs = list(sys.modules.items())
    stale = {}
    for name, module in pairs:
        held = getattr(module, "tables", None)
        if held is real or not callable(held):
            continue
        home = getattr(held, "__module__", None) or ""
        if home == "vsdd" or home.startswith("vsdd."):
            continue
        if home == name:
            continue
        stale[name] = module
    return stale


@pytest.fixture(autouse=True)
def policy_tables_standing():
    """Every loaded module of the process that carries a name ``tables``
    holds a lawful bearer when a test has run (ORCH-486): the policy
    function ``vsdd.hooks.policy.tables`` itself, a function of the
    ``vsdd`` package's own, or the module's own definition, as the comment
    block above the pair says. The package's own bearers, and any module
    outside the package that imported the function by name, are read -- a
    module's own ``def tables`` is spared. The restore happens before the
    failure, so the next test starts whole whatever the verdict."""
    try:
        from vsdd.hooks import policy as policy_module
    except ImportError:
        yield
        return
    yield
    stale = _stale_tables_holders(policy_module.tables)
    if not stale:
        return
    for name, module in stale.items():
        module.tables = policy_module.tables
    pytest.fail(
        "the test left a stale copy of vsdd.hooks.policy.tables in "
        + ", ".join(sorted(stale))
        + " (ORCH-486): the module bound the function by name while the "
        "test's stand-in stood in policy. Replace policy.tables only "
        "through monkeypatch, and import no module that binds it inside "
        "the patched window.",
        pytrace=False,
    )


@pytest.fixture(autouse=True, scope="session")
def policy_tables_bound_once():
    """The modules that bind ``vsdd.hooks.policy.tables`` by name are
    loaded before any test can replace the function, so no first import of
    them can happen inside a test's patched window (ORCH-486)."""
    import vsdd.hooks.paths  # noqa: F401
    import vsdd.rules.read_walls  # noqa: F401
    import vsdd.rules.write_scopes  # noqa: F401
    yield


# ---------------------------------------------------------------------------
# The suite's default verdict of the step store (decision D6; RS P5, Q3).
#
# A ``store_step`` call in the suite that passes no verdict is a call of a
# step of a shipped run: the fixture changes the keyword's default, once,
# and every test that wants the product's refusal puts the default back as
# ``st::door`` does. The product default stays ``None``; ``lk::store_calls``
# holds that every product call of ``store_step`` passes ``origin=``.


@pytest.fixture(autouse=True, scope="session")
def store_step_shipped_origin():
    """D6 (RS P5, Q3): in the suite a ``store_step`` call that passes no
    verdict stores — the keyword's default is bent to a shipped verdict for
    the whole session, and every test that wants the product's refusal puts
    the default back as ``st::door`` does. Session-scoped, so module-scoped
    fixtures are covered too; ``lk::store_calls`` holds that every product
    call passes ``origin=``."""
    from vsdd.state import steps as step_store
    from tests.unit.caller_markers import shipped

    defaults = step_store.store_step.__kwdefaults__
    if defaults is None:
        yield
        return
    original = defaults.get("origin", None)
    defaults["origin"] = shipped()
    yield
    defaults["origin"] = original


# ---------------------------------------------------------------------------
# The origin-refusal events a test's own project holds (decision D36; the
# riders of origin-refusals, widen-origin-refusals-r3-C1-2).
#
# Every refusal of the three script-origin doors -- the survey's
# ``shipped_script`` row, the dispatcher's run gate, the step-results rule --
# writes one ``origin.refused`` event, and the event lands under the calling
# project, in the test's own temporary folder. A test that meets the refusal
# must assert it: one that asserts a refusal of its own and instead meets the
# origin refusal would else pass unseen, and no red-green differential can
# find it. The fixture reads the events of the test's own temp project at the
# teardown and fails a test whose project holds a refusal event the test does
# not assert; a test that asserts the refusal -- ``[origin/`` in an answer, or
# the event -- takes ``@pytest.mark.origin_refused``, registered in
# ``pytest_configure``.


def _pass_over_unscannable(error: OSError) -> None:
    """Pass a directory of the walk whose scan faults over (ORCH-544).

    The product writes an event log through its path, so nothing a test's
    project wrote can lie below a directory that cannot be opened by its
    name -- a chain built past the system's path limit -- and the answer is
    the same on every Python of the range: the pathlib of 3.11 raises at
    such a directory and the pathlib of 3.12 and later passes it over. The
    file's other walk answers the other way on purpose: the cache
    snapshot's ``os.walk(subtree, onerror=_raise)`` fails the run when a
    cache folder cannot be measured.
    """


def _refusal_event_files(project: Path) -> list[str]:
    """The paths under ``project`` whose event log holds an
    ``origin.refused`` line, relative to ``project``; unreadable files are
    passed by, the way a fault of the log never changes the refusal. A
    directory whose own scan faults -- one built past the system's path
    limit -- is passed over with what lies below it
    (:func:`_pass_over_unscannable`)."""
    found: list[Path] = []
    for dirpath, _dirnames, filenames in os.walk(project, onerror=_pass_over_unscannable):
        for name in filenames:
            if name.endswith(".jsonl"):
                found.append(Path(dirpath, name))
    seen: list[str] = []
    for path in sorted(found):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            if "origin.refused" not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "origin.refused":
                seen.append(str(path.relative_to(project)))
                break
    return seen


@pytest.fixture(autouse=True)
def origin_refused_asserted(request, tmp_path):
    """Fail a test whose own temp project holds an ``origin.refused`` event
    the test does not assert (widen-origin-refusals-r3-C1-2). The events of
    the test's own temp project only are read; a test marked
    ``origin_refused`` says it asserts the refusal, and answers nothing."""
    yield
    if request.node.get_closest_marker("origin_refused") is not None:
        return
    seen = _refusal_event_files(tmp_path)
    if seen:
        pytest.fail(
            "the test's project holds an origin.refused event the test does "
            "not assert (widen-origin-refusals-r3-C1-2): "
            + ", ".join(seen)
            + ". A test that meets a refusal of the script-origin doors "
            "asserts it; take @pytest.mark.origin_refused when the assertion "
            "is the refusal the test was written for.",
            pytrace=False,
        )


# ---------------------------------------------------------------------------
# The suite-wide refusal of a name that is no UTF-8 (fix-hosted-15,
# ORCH-1066).
#
# macOS refuses to CREATE an entry whose last name does not decode as
# UTF-8: APFS answers ``OSError 92, Illegal byte sequence`` -- Linux does
# not, so a test that builds such a name on the disk passes here and never
# reaches its first assertion on the runner, which is how 22 tests of the
# hosted run 47746986580 went red. The AST lint of the round
# (next/tests/lint/test_fix_hosted_15_names_and_tools.py) reads the literal
# spellings only; the refusals below stand over every in-process spelling
# of the suite, the way the kept play instrument
# .check/hosted-run-47746986580/eilseq_emul.py works for one file: the
# calls that create an entry are wrapped for the pytest process alone --
# ``io.open``, ``builtins.open`` and ``_io.open`` in the write modes,
# ``io.FileIO`` in the write modes, ``os.open`` with ``O_CREAT``,
# ``os.mkdir``, ``os.makedirs``, ``os.rename``, ``os.replace``,
# ``os.symlink``, ``os.link``, ``os.mkfifo`` and ``os.mknod`` -- and a
# call whose created entry's last name does not decode as UTF-8 raises
# ``OSError(92, "Illegal byte sequence")`` before the entry can stand.
# ``io.FileIO`` is wrapped by a SUBCLASS of the class the name held, so a
# wrapped call returns an instance of that subclass, ``fileio_wrapped``,
# and no ``FileIO``: ``isinstance(x, io.FileIO)`` holds as before (the
# class standings of an instance are kept), and the exact type of the
# returned object does not -- an object tested with ``type(x) is
# io.FileIO`` answers False under 3.11 to 3.15. A name handed to a
# reader, to git's standard input or to a function under
# test creates nothing and is not refused; the fixture of
# tests/hooks/test_fix_git_write_rows.py carries its one non-UTF-8 name
# into the index in bytes and is never touched by this. Nothing is wrapped
# in a child process and nothing is written.


def _refuse_non_utf8_name(path) -> None:
    """Raise the macOS error when the last name of ``path`` -- the entry a
    creating call would make -- does not decode as UTF-8: a ``str`` that
    holds a lone surrogate does not, and neither do bytes that are no
    UTF-8. A path whose parts are not names (an integer file descriptor,
    ``None``) is passed."""
    try:
        raw = os.fsencode(path)
    except TypeError:
        return
    last = raw.rstrip(b"/").rsplit(b"/", 1)[-1]
    try:
        last.decode("utf-8")
    except UnicodeDecodeError:
        raise OSError(92, "Illegal byte sequence", os.fsdecode(raw)) from None


def _install_non_utf8_name_refusal():
    """Wrap the entry-creating calls of the test process (see the section
    comment), and return the callable that puts the real ones back. Every
    wrapper takes the parameter names the real call takes, so a keyword the
    real call takes reaches it and a keyword it refuses is refused by it as
    before (ORCH-1173)."""
    io_open_before = io.open
    builtins_open_before = builtins.open
    io_module_open_before = _io.open
    fileio_before = io.FileIO
    real = (os.open, os.mkdir, os.makedirs, os.rename, os.replace,
            os.symlink, os.link, os.mkfifo, os.mknod)
    (
        real_os_open,
        real_os_mkdir,
        real_os_makedirs,
        real_os_rename,
        real_os_replace,
        real_os_symlink,
        real_os_link,
        real_os_mkfifo,
        real_os_mknod,
    ) = real

    def make_open_wrapped(over):
        # one wrapper's code for both names: each name is wrapped over what
        # THAT name held at the install, so a wrapper laid on one of them
        # before the install is still reached through it (ORCH-1173)
        def open_wrapped(file, mode="r", *args, **kwargs):
            if not isinstance(file, int) and any(letter in mode for letter in "wax+"):
                _refuse_non_utf8_name(file)
            return over(file, mode, *args, **kwargs)

        return open_wrapped

    def os_open_wrapped(path, flags, *args, **kwargs):
        if flags & os.O_CREAT:
            _refuse_non_utf8_name(path)
        return real_os_open(path, flags, *args, **kwargs)

    def mkdir_wrapped(path, *args, **kwargs):
        _refuse_non_utf8_name(path)
        return real_os_mkdir(path, *args, **kwargs)

    def makedirs_wrapped(name, *args, **kwargs):
        _refuse_non_utf8_name(name)
        return real_os_makedirs(name, *args, **kwargs)

    def rename_wrapped(src, dst, *args, **kwargs):
        _refuse_non_utf8_name(dst)
        return real_os_rename(src, dst, *args, **kwargs)

    def replace_wrapped(src, dst, *args, **kwargs):
        _refuse_non_utf8_name(dst)
        return real_os_replace(src, dst, *args, **kwargs)

    def symlink_wrapped(src, dst, *args, **kwargs):
        _refuse_non_utf8_name(dst)
        return real_os_symlink(src, dst, *args, **kwargs)

    def link_wrapped(src, dst, *args, **kwargs):
        _refuse_non_utf8_name(dst)
        return real_os_link(src, dst, *args, **kwargs)

    def mkfifo_wrapped(path, *args, **kwargs):
        _refuse_non_utf8_name(path)
        return real_os_mkfifo(path, *args, **kwargs)

    def mknod_wrapped(path, *args, **kwargs):
        _refuse_non_utf8_name(path)
        return real_os_mknod(path, *args, **kwargs)

    def make_fileio_wrapped(over):
        # FileIO cannot stand in as a bare function: the name is a class and
        # stays one, so an instance passes ``isinstance(x, io.FileIO)`` as
        # before and the wrapper refuses where the constructor would create
        class fileio_wrapped(over):
            def __init__(self, file, mode="r", *args, **kwargs):
                if not isinstance(file, int) and any(
                    letter in mode for letter in "wax+"
                ):
                    _refuse_non_utf8_name(file)
                super().__init__(file, mode, *args, **kwargs)

        return fileio_wrapped

    # one wrapper object per distinct callable: each name is wrapped over
    # what THAT name held at the install, so a wrapper laid on one of them
    # before the install is still reached through it (ORCH-1173); on
    # CPython ``io.open`` is ``_io.open``, and one wrapper then serves both
    # names
    open_wrappers = {}
    for held in (io_open_before, builtins_open_before, io_module_open_before):
        if held not in open_wrappers:
            open_wrappers[held] = make_open_wrapped(held)
    io.open = open_wrappers[io_open_before]
    builtins.open = open_wrappers[builtins_open_before]
    _io.open = open_wrappers[io_module_open_before]
    io.FileIO = make_fileio_wrapped(fileio_before)
    os.open, os.mkdir, os.makedirs = (
        os_open_wrapped,
        mkdir_wrapped,
        makedirs_wrapped,
    )
    os.rename, os.replace, os.symlink, os.link = (
        rename_wrapped,
        replace_wrapped,
        symlink_wrapped,
        link_wrapped,
    )
    os.mkfifo, os.mknod = mkfifo_wrapped, mknod_wrapped

    def restore():
        io.open = io_open_before
        builtins.open = builtins_open_before
        _io.open = io_module_open_before
        io.FileIO = fileio_before
        os.open, os.mkdir, os.makedirs = real[0], real[1], real[2]
        os.rename, os.replace = real[3], real[4]
        os.symlink, os.link = real[5], real[6]
        os.mkfifo, os.mknod = real[7], real[8]

    return restore


# ---------------------------------------------------------------------------
# The take budget's fresh start (ORCH-1886).


@pytest.fixture(autouse=True)
def fresh_take_budget():
    """Every test takes from a take budget not yet begun: the tests run
    many ``vsdd`` commands in one pytest process while the product runs one
    command to a process, so without a fresh start at every test's edge the
    process-wide deadline ``vsdd.state.claims._budget_until`` an earlier
    test's take started would stand against a later test already partly or
    wholly spent (ORCH-1886). The home patches through a ``MonkeyPatch`` of
    its own and asks for no ``monkeypatch`` fixture: asked for here, that
    fixture would be set up before the guards above and undo a test's
    stand-in only after they have judged."""
    from vsdd.state import claims

    with pytest.MonkeyPatch.context() as home:
        home.setattr(claims, "_budget_until", 0.0)
        yield
