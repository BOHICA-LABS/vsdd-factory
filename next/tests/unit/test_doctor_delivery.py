"""The branch-protection lines against the gh double (plan doctor.md 7,
``td:judge``, ``td:lines``, ``td:causes``).

D10 by hand, A and B each; every cause answers with its reason and its
sentence and never ``protected``; ``local`` mode asks the tool's login and
nothing else.
"""

from __future__ import annotations

import json
import os
import subprocess

import pytest

from tests.unit import _doctor_support as sup
from tests.unit import delivery_pr_fixtures as dpf

API = "repos/acme/tally"

#: The double first, then the stand-ins, then the real uv and the system.
DPATH = os.pathsep.join([
    str(dpf.DOUBLE_DIR), "{home}/standins", sup.uv_bin_dir(), "/usr/bin", "/bin",
])


def dpath(home) -> str:
    return DPATH.replace("{home}", str(home))


def denv(ns, home) -> dict:
    """The PATH that finds the double, and the double's state."""
    return {"PATH": dpath(home), "GH_DOUBLE_STATE": str(ns.state_dir),
            "GIT_CONFIG_GLOBAL": os.environ.get("GIT_CONFIG_GLOBAL", "")}


@pytest.fixture(autouse=True)
def clean_global_git(tmp_path, monkeypatch):
    """A global git config of this test's own: the machine's real
    ``commit.gpgsign`` must not turn every sandbox probe into a signing
    test, and the identity stays the fixture's."""
    cfg = tmp_path / "gitconfig"
    cfg.write_text("[user]\n\temail = doctor@example.test\n\tname = Doctor Test\n",
                   encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(cfg))
    return cfg

RULES_HELD = json.dumps([
    {"type": "pull_request", "ruleset_id": 7},
])
RULESET_HELD = json.dumps({"current_user_can_bypass": "never"})
RULESET_PR_ONLY = json.dumps({"current_user_can_bypass": "pull_requests_only"})
RULESET_ALWAYS = json.dumps({"current_user_can_bypass": "always"})
RULESET_EXEMPT = json.dumps({"current_user_can_bypass": "exempt"})


def set_api(state_dir, **table):
    from tests.doubles.gh import control

    answers = {f"{API}/{key}": value for key, value in table.items()}
    answers.setdefault("user", [200, json.dumps({"login": "octo"})])
    control.set_api(state_dir, answers)


@pytest.fixture
def home(tmp_path):
    out = sup.make_home(tmp_path)
    (out / "standins").mkdir(parents=True, exist_ok=True)
    return out


@pytest.fixture
def pr_project(tmp_path, monkeypatch):
    return dpf.deliverable_pr(tmp_path, monkeypatch)


def pr_lines(pr_project, home):
    from vsdd.doctor import checks_delivery

    env = sup.env_of(pr_project.root, home=home, environ={"PATH": dpath(home)})
    return checks_delivery.branches(env)


def develop(lines):
    found = [one for one in lines if one.data.get("branch") == "develop"]
    assert len(found) == 1, [(one.id, one.data) for one in lines]
    return found[0]


# ---------------------------------------------------------------- td:judge ---

def test_ruleset_never_and_pull_requests_only_hold(pr_project, home):
    set_api(pr_project.state_dir,
            **{"rules/branches/develop": [200, RULES_HELD],
               "rulesets/7": [200, RULESET_HELD]})
    assert develop(pr_lines(pr_project, home)).data["answer"] == "protected"

    from tests.doubles.gh import control

    control.set_api(pr_project.state_dir, {f"{API}/rulesets/7": [200, RULESET_PR_ONLY]})
    assert develop(pr_lines(pr_project, home)).data["answer"] == "protected"


def test_always_is_a_bypass_not_protection(pr_project, home):
    set_api(pr_project.state_dir,
            **{"rules/branches/develop": [200, RULES_HELD],
               "rulesets/7": [200, RULESET_ALWAYS],
               "branches/develop/protection": [200, json.dumps({})],
               "branches/develop": [200, json.dumps({"protected": False})]})
    line = develop(pr_lines(pr_project, home))
    assert line.data["answer"] == "not protected"
    assert line.data["reason"] == "bypass"


def test_never_beside_exempt_holds(pr_project, home):
    rules = json.dumps([
        {"type": "pull_request", "ruleset_id": 7},
        {"type": "pull_request", "ruleset_id": 8},
    ])
    set_api(pr_project.state_dir,
            **{"rules/branches/develop": [200, rules],
               "rulesets/7": [200, RULESET_HELD],
               "rulesets/8": [200, RULESET_EXEMPT]})
    assert develop(pr_lines(pr_project, home)).data["answer"] == "protected"


def test_protection_b_paths(pr_project, home):
    held = json.dumps({
        "required_pull_request_reviews": {"required_approving_review_count": 1},
        "bypass_pull_request_allowances": {"users": [], "teams": [], "apps": []},
        "enforce_admins": {"enabled": True},
    })
    set_api(pr_project.state_dir,
            **{"branches/develop/protection": [200, held]})
    assert develop(pr_lines(pr_project, home)).data["answer"] == "protected"

    # enforce_admins off and the login is no admin: still held (the repo
    # lookup answers 200 with the permissions object, WR-doctor-3)
    off = json.loads(held)
    off["enforce_admins"] = {"enabled": False}
    set_api(pr_project.state_dir,
            **{"branches/develop/protection": [200, json.dumps(off)]})
    set_exact(pr_project.state_dir,
              **{API: [200, json.dumps({"permissions": {"admin": False}})]})
    assert develop(pr_lines(pr_project, home)).data["answer"] == "protected"

    # a bypass through the allowance's users list
    bypass = json.loads(held)
    bypass["bypass_pull_request_allowances"] = {
        "users": [{"login": "octo"}], "teams": [], "apps": []}
    set_api(pr_project.state_dir,
            **{"branches/develop/protection": [200, json.dumps(bypass)]})
    line = develop(pr_lines(pr_project, home))
    assert line.data["answer"] == "not protected"
    assert line.data["reason"] == "bypass"


def test_unread_answers(pr_project, home):
    # A's ruleset answer is not the tables'
    set_api(pr_project.state_dir,
            **{"rules/branches/develop": [200, RULES_HELD],
               "rulesets/7": [200, json.dumps({"odd": True})],
               "branches/develop": [200, json.dumps({"protected": True})]})
    line = develop(pr_lines(pr_project, home))
    assert line.status == "unmeasured"
    assert line.data["reason"] == "rules_unreadable"

    # B: the protection is gone but the branch says protected
    set_api(pr_project.state_dir,
            **{"rules/branches/develop": [404, json.dumps({"message": "no"})],
               "branches/develop/protection": [404, json.dumps({"message": "no"})],
               "branches/develop": [200, json.dumps({"protected": True})]})
    line = develop(pr_lines(pr_project, home))
    assert line.status == "unmeasured"
    assert line.data["reason"] == "rules_unreadable"


def test_branch_404_twice_is_answer_unreadable(pr_project, home):
    set_api(pr_project.state_dir,
            **{"rules/branches/develop": [404, json.dumps({"message": "no"})],
               "branches/develop/protection": [404, json.dumps({"message": "no"})],
               "branches/develop": [404, json.dumps({"message": "no"})]})
    line = develop(pr_lines(pr_project, home))
    assert line.status == "unmeasured"
    assert line.data["reason"] == "answer_unreadable"


def test_branch_with_space_and_accent_encodes(pr_project, home):
    from tests.doubles.gh import control
    from vsdd.delivery import host as hm

    branch = "rel/é 1"
    control.set_api(pr_project.state_dir, {
        f"{API}/rules/branches/rel/%C3%A9%201": [200, RULES_HELD],
        f"{API}/rulesets/7": [200, RULESET_HELD],
    })
    answer = hm.protection(pr_project.root, hm.serves(dpf.ADDRESS), branch,
                           environ=denv(pr_project, home))
    assert answer["answer"] == "protected"
    calls = control.calls(pr_project.state_dir)
    paths = [one["argv"][-1] for one in calls if one["argv"][:2] == ["api", "-i"]]
    assert f"{API}/rules/branches/rel/%C3%A9%201" in paths


# ------------------------------------------------- td:judge, GitHub's shape ---
# (WR-doctor-3: the allowances nest inside required_pull_request_reviews, and
# held is marked only after every lookup has answered.)

NESTED_REVIEWS = {"required_approving_review_count": 1}


def set_exact(state_dir, **table):
    from tests.doubles.gh import control

    control.set_api(state_dir, dict(table))


def test_nested_allowance_users_bypass(pr_project, home):
    reviews = {**NESTED_REVIEWS, "bypass_pull_request_allowances":
               {"users": [{"login": "octo"}], "teams": [], "apps": []}}
    set_exact(pr_project.state_dir,
              **{"user": [200, json.dumps({"login": "octo"})],
                 f"{API}/rules/branches/develop": [404, json.dumps({"message": "no"})],
                 f"{API}/branches/develop/protection": [200, json.dumps(
                     {"required_pull_request_reviews": reviews})]})
    line = develop(pr_lines(pr_project, home))
    assert line.data["answer"] == "not protected"
    assert line.data["reason"] == "bypass"


def test_nested_teams_are_unread_never_beside_held(pr_project, home):
    reviews = {**NESTED_REVIEWS, "bypass_pull_request_allowances":
               {"users": [], "teams": ["crew"], "apps": []}}
    set_exact(pr_project.state_dir,
              **{"user": [200, json.dumps({"login": "octo"})],
                 f"{API}/rules/branches/develop": [404, json.dumps({"message": "no"})],
                 f"{API}/branches/develop/protection": [200, json.dumps(
                     {"required_pull_request_reviews": reviews})]})
    line = develop(pr_lines(pr_project, home))
    assert line.status == "unmeasured"
    assert line.data["reason"] == "rules_unreadable"


def test_a_failing_login_lookup_is_unread_not_held(pr_project, home):
    from vsdd.delivery import host as hm

    set_exact(pr_project.state_dir,
              **{"user": [200, "not json at all"],
                 f"{API}/rules/branches/develop": [404, json.dumps({"message": "no"})],
                 f"{API}/branches/develop/protection": [200, json.dumps(
                     {"required_pull_request_reviews": dict(NESTED_REVIEWS)})]})
    answer = hm.protection(pr_project.root, hm.serves(dpf.ADDRESS), "develop",
                           environ=denv(pr_project, home))
    assert answer == {"branch": "develop", "answer": "unmeasured",
                      "reason": "rules_unreadable"}


def test_a_failing_admin_lookup_is_unread_not_held(pr_project, home):
    from vsdd.delivery import host as hm

    set_exact(pr_project.state_dir,
              **{"user": [200, json.dumps({"login": "octo"})],
                 f"{API}/rules/branches/develop": [404, json.dumps({"message": "no"})],
                 f"{API}/branches/develop/protection": [200, json.dumps(
                     {"required_pull_request_reviews": dict(NESTED_REVIEWS),
                      "enforce_admins": {"enabled": False}})],
                 f"{API}": [200, "garbage not json"]})
    answer = hm.protection(pr_project.root, hm.serves(dpf.ADDRESS), "develop",
                           environ=denv(pr_project, home))
    assert answer == {"branch": "develop", "answer": "unmeasured",
                      "reason": "rules_unreadable"}


@pytest.mark.parametrize("status", [500, 403])
def test_admin_lookup_at_a_host_fault_is_unmeasured(pr_project, home, status):
    """WR-doctor-3: the admin lookup answering 500 or 403 beside
    ``enforce_admins.enabled`` false is an unread rule, never ``not admin``
    read as ``protected`` — the check does not pass when it cannot measure."""
    from vsdd.delivery import host as hm

    set_exact(pr_project.state_dir,
              **{"user": [200, json.dumps({"login": "octo"})],
                 f"{API}/rules/branches/develop": [404, json.dumps({"message": "no"})],
                 f"{API}/branches/develop/protection": [200, json.dumps(
                     {"required_pull_request_reviews": dict(NESTED_REVIEWS),
                      "enforce_admins": {"enabled": False}})],
                 f"{API}": [status, json.dumps({"message": "Trouble"})]})
    answer = hm.protection(pr_project.root, hm.serves(dpf.ADDRESS), "develop",
                           environ=denv(pr_project, home))
    assert answer == {"branch": "develop", "answer": "unmeasured",
                      "reason": "rules_unreadable"}, answer


def test_branch_lookup_at_500_is_unmeasured(pr_project, home):
    """WR-doctor-3: the branch lookup answering 500 is unread, never a
    silent ``not protected``/``no_rule``."""
    from vsdd.delivery import host as hm

    set_exact(pr_project.state_dir,
              **{"user": [200, json.dumps({"login": "octo"})],
                 f"{API}/rules/branches/develop": [404, json.dumps({"message": "no"})],
                 f"{API}/branches/develop/protection": [404, json.dumps({"message": "no"})],
                 f"{API}/branches/develop": [500, json.dumps({"message": "Trouble"})]})
    answer = hm.protection(pr_project.root, hm.serves(dpf.ADDRESS), "develop",
                           environ=denv(pr_project, home))
    assert answer == {"branch": "develop", "answer": "unmeasured",
                      "reason": "rules_unreadable"}, answer


def test_a_401_login_answers_not_logged_in(tmp_path, home, monkeypatch):
    """WR-doctor-4: the user lookup answering 401 is the login's cause: the
    tool status says not_logged_in, the pr-mode host-tool line fails with the
    ``auth login`` remedy, and the run exits 1."""
    ns = dpf.deliverable_pr(tmp_path, monkeypatch)
    set_exact(ns.state_dir, **{"user": [401, json.dumps({"message": "Bad credentials"})]})
    answer = host_tool_status(ns, home)
    assert answer["reason"] == "not_logged_in"
    code, out, _err = sup.doctor(ns.root, "doctor", "--json", home=home,
                                 environ=denv(ns, home), tty=True)
    built = json.loads(out)
    line = sup.find_line(built, "machine.host-tool")
    assert line["status"] == "fail"
    assert "auth login" in line["fix"]
    assert sup.find_line(built, "sandbox.host-api")["status"] == "unmeasured"
    assert code == 1


def host_tool_status(ns, home):
    """The real ``tool_status`` against the double, with doctor's environment."""
    from vsdd.delivery import host as hm

    return hm.tool_status(ns.root, environ=denv(ns, home))


# --------------------------------------------------------------- td:lines ---

def _selftest_all_blocked(plugin_root, environ):
    """ORCH-89: the gates' selftest stood in. The shape is one real run's
    (``vsdd hooks selftest`` on this tree at 46a69e0e, 2026-12-02: exit 0,
    every case blocked), so the test measures the doctor's branch lines and
    its exit, not the machine's speed."""
    cases = [
        {"rule": "decisions", "code": "bad_grammar", "status": "blocked"},
        {"rule": "tests-first", "code": "no_red_evidence", "status": "blocked"},
        {"rule": "merge-guard", "code": "commit_on_guarded", "status": "blocked"},
        {"rule": "step-results", "code": "run_not_live", "status": "blocked"},
        {"rule": "write-scopes", "code": "shell_state_write", "status": "blocked"},
        {"rule": "gate-guard", "code": "person_only", "status": "blocked"},
        {"rule": "read-walls", "code": "class_denied", "status": "blocked"},
        {"rule": "artifacts", "code": "unknown_artifact_path", "status": "blocked"},
        {"rule": "secrets", "code": "env_file_read_direct", "status": "blocked"},
        {"rule": "spike-bounds", "code": "no_open_entry", "status": "blocked"},
    ]
    return ({"cases": cases, "gates": []}, 0)


def test_branches_keys_and_exit(tmp_path, home, monkeypatch):
    ns = dpf.deliverable_pr(tmp_path, monkeypatch)
    set_api(ns.state_dir,
            **{"rules/branches/develop": [200, RULES_HELD],
               "rulesets/7": [200, RULESET_HELD],
               "rules/branches/main": [200, RULES_HELD]})
    from vsdd.cli import cmd_hooks

    monkeypatch.setattr(cmd_hooks, "selftest", _selftest_all_blocked)
    code, out, _err = sup.doctor(ns.root, "doctor", "--json", home=home,
                             environ=denv(ns, home), tty=True)
    built = json.loads(out)
    assert code == 0
    assert built["branches"], "the pr-mode run carries the branch answers"
    for entry in built["branches"]:
        assert set(entry) == {"branch", "login", "answer", "reason"}
        assert entry["answer"] in ("protected", "not protected", "unmeasured")
        assert entry["login"] == "octo"
    for one in built["checks"]:
        if one["id"].startswith("delivery.branches"):
            assert one["status"] in ("ok", "warn", "unmeasured")


def test_pr_mode_line_claims_no_guard_of_its_own(tmp_path, home, monkeypatch):
    """WR-doctor-17: the pr-mode delivery.mode line does not say the
    branches are guarded on the host — the branch rows measure them."""
    ns = dpf.deliverable_pr(tmp_path, monkeypatch)
    code, out, _err = sup.doctor(ns.root, "doctor", "--json", home=home,
                                 environ=denv(ns, home), tty=True)
    built = json.loads(out)
    line = sup.find_line(built, "delivery.mode")
    assert line["status"] == "ok"
    assert "guarded on the host" not in line["summary"]
    assert "measured against the host's rules" in line["summary"]


def test_local_mode_makes_no_host_call_but_the_login(tmp_path, home, monkeypatch):
    ns = dpf.deliverable_pr(tmp_path, monkeypatch)
    from tests.doubles.gh import control
    from tests.unit import _repo

    _repo.set_keys(ns.root, "delivery", mode="local")
    code, out, _err = sup.doctor(ns.root, "doctor", "--json", home=home,
                             environ=denv(ns, home), tty=True)
    built = json.loads(out)
    calls = [one["argv"] for one in control.calls(ns.state_dir)]
    # the double logs its own argv, without the leading program name
    assert all(one[:2] == ["api", "-i"] and one[2] == "user" for one in calls), calls

    line = sup.find_line(built, "delivery.mode")
    assert line["status"] == "ok"
    remote_line = sup.find_line(built, "delivery.mode.remote")
    assert remote_line["status"] == "warn"
    assert 'mode = "pr"' in remote_line["summary"]

    _repo.set_keys(ns.root, "delivery", mode="pr")
    code, out, _err = sup.doctor(ns.root, "doctor", "--json", home=home,
                             environ=denv(ns, home), tty=True)
    built = json.loads(out)
    assert "delivery.mode.remote" not in [one["id"] for one in built["checks"]]


def test_hub_project_answers_one_line(tmp_path, home, monkeypatch):
    ns = dpf.deliverable_pr(tmp_path, monkeypatch)
    from tests.unit import _repo

    _repo.set_keys(ns.root, "project", layout="hub")
    code, out, _err = sup.doctor(ns.root, "doctor", "--json", home=home,
                             environ=denv(ns, home), tty=True)
    built = json.loads(out)
    hub = sup.find_line(built, "delivery.branches")
    # the built answer (hub-state's 3.9): the top-level row is skipped,
    # naming delivery.hub, whose per-member lines stand beside it
    assert hub["id"] == "delivery.branches.hub"
    assert hub["status"] == "skipped"
    assert "delivery.hub" in hub["summary"]


def test_team_placeholder_lines(tmp_path, home, monkeypatch):
    ns = dpf.deliverable_pr(tmp_path, monkeypatch)
    from tests.unit import _repo

    _repo.set_keys(ns.root, "team", enabled=True)
    code, out, _err = sup.doctor(ns.root, "doctor", "--json", home=home,
                             environ=denv(ns, home), tty=True)
    built = json.loads(out)
    # team use on: the placeholder's four rows measure (tp:team, team-sync)
    ids = {line["id"] for line in built["checks"]}
    for row in ("team.preflight", "team.addresses", "team.state-length", "team.rules"):
        assert any(i == row or i.startswith(row + ".") for i in ids), row


# -------------------------------------------------------------- td:causes ---

def test_every_cause_answers_and_never_protects(pr_project, home, monkeypatch):
    from vsdd.doctor import checks_delivery
    from vsdd.state import remotes
    from vsdd.state.gitrun import GitError

    for reason in ("tool_missing", "not_logged_in", "no_answer"):
        env = sup.env_of(pr_project.root, home=home)
        env.cache["tool_status"] = {"tool": "gh", "found": reason != "tool_missing",
                                    "login": "", "reason": reason}
        for line in checks_delivery.branches(env):
            assert line.status == "unmeasured"
            assert line.data["answer"] == "unmeasured"
            assert line.data["reason"] == reason
            assert line.summary
            assert "may be unprotected" in line.summary

    for status in ("ambiguous", "other_ref", "none"):
        def choice(root, branch, _status=status):
            return remotes.Choice(branch=branch, status=_status, remote="",
                                  message="the message")

        monkeypatch.setattr(remotes, "branch_remote", choice)
        env = sup.env_of(pr_project.root, home=home)
        for line in checks_delivery.branches(env):
            assert line.status == "unmeasured"
            assert line.data["answer"] == "unmeasured"
            assert line.data["reason"] in ("remote_ambiguous", "no_remote")
    monkeypatch.undo()

    def boom(root, branch):
        raise GitError("git exploded", 128, "exploded")

    monkeypatch.setattr(remotes, "branch_remote", boom)
    env = sup.env_of(pr_project.root, home=home)
    for line in checks_delivery.branches(env):
        assert line.status == "unmeasured"
        assert line.data["reason"] == "remote_ambiguous"


def test_unserved_host_is_a_cause(tmp_path, home, monkeypatch):
    ns = dpf.deliverable_pr(tmp_path, monkeypatch)
    from tests.unit import _repo

    _repo.set_keys(ns.root, "delivery", mode="pr")
    set_api(ns.state_dir)
    subprocess.run(["git", "-C", str(ns.root), "config", "remote.up.url",
                    "https://gitlab.com/acme/other.git"], check=True,
                   capture_output=True)
    code, out, _err = sup.doctor(ns.root, "doctor", "--json", home=home,
                             environ=denv(ns, home), tty=True)
    built = json.loads(out)
    for one in built["checks"]:
        if one["id"].startswith("delivery.branches"):
            assert one["status"] == "unmeasured"
            assert one["data"]["reason"] == "host_unserved"


# ------------------------------------------------------ WR-doctor-5's order ---

def test_two_remotes_use_the_integration_choice_for_both(pr_project, home):
    """D10 asks the remote of the integration branch once, for both lines: a
    release branch with no upstream of its own still goes through it (the
    per-branch lookup breaks this into remote_ambiguous)."""
    from tests.unit import _repo

    _repo.set_keys(pr_project.root, "branches", release="main")
    subprocess.run(["git", "-C", str(pr_project.root), "remote", "add", "spare",
                    "https://github.com/acme/spare.git"], check=True,
                   capture_output=True)
    set_api(pr_project.state_dir,
            **{"rules/branches/develop": [200, RULES_HELD],
               "rulesets/7": [200, RULESET_HELD],
               "rules/branches/main": [200, RULES_HELD]})
    lines = pr_lines(pr_project, home)
    assert len(lines) == 2, [(one.id, one.data) for one in lines]
    for one in lines:
        assert one.data["answer"] == "protected", (one.data["branch"], one.data)


def test_gitlab_remote_without_the_tool_is_host_unserved(tmp_path, home, monkeypatch):
    """D10's cause order: the host the remote is served by is asked before
    the tool's login — a GitLab remote with no tool on PATH answers
    host_unserved, never tool_missing."""
    ns = dpf.deliverable_pr(tmp_path, monkeypatch)
    from tests.unit import _repo

    _repo.set_keys(ns.root, "delivery", mode="pr")
    subprocess.run(["git", "-C", str(ns.root), "remote", "add", "gl",
                    "https://gitlab.com/acme/other.git"], check=True,
                   capture_output=True)
    subprocess.run(["git", "-C", str(ns.root), "config", "branch.develop.remote",
                    "gl"], check=True, capture_output=True)
    # no double, no gh stand-in: the tool is simply not there
    path = os.pathsep.join([str(home / "standins"), sup.uv_bin_dir(),
                            "/usr/bin", "/bin"])
    from vsdd.doctor import checks_delivery

    env = sup.env_of(ns.root, home=home, environ={"PATH": path})
    for line in checks_delivery.branches(env):
        assert line.data["reason"] == "host_unserved", line


def test_local_mode_with_a_cold_cache_makes_no_call(tmp_path, home, monkeypatch):
    """WR-doctor-7 (3): local mode's branch rows touch no host even when the
    tool status is not cached yet (a warm cache hides a host call)."""
    from tests.doubles.gh import control
    from tests.unit import _repo

    ns = dpf.deliverable_pr(tmp_path, monkeypatch)
    _repo.set_keys(ns.root, "delivery", mode="local")
    from vsdd.doctor import checks_delivery

    env = sup.env_of(ns.root, home=home, environ={"PATH": dpath(home)})
    lines = checks_delivery.branches(env)
    assert control.calls(ns.state_dir) == []
    assert [one.status for one in lines] == ["skipped"]


def test_blocked_api_is_a_fail_line_and_exit_1(tmp_path, home, monkeypatch):
    """WR-doctor-4: a non-zero exit with no status line is no_answer, so in
    pr mode the sandbox.host-api line fails and the run exits 1."""
    ns = dpf.deliverable_pr(tmp_path, monkeypatch)
    from tests.doubles.gh import control

    control.fail(ns.state_dir, ["api", "-i"], exit=1, stderr="")
    code, out, _err = sup.doctor(ns.root, "doctor", "--json", home=home,
                                 environ=denv(ns, home), tty=True)
    built = json.loads(out)
    assert sup.find_line(built, "sandbox.host-api")["status"] == "fail"
    assert code == 1


# ------------------------------------------------ co-final-product-110-C2-2 ---

def test_standins_in_home_are_on_the_delivery_path(tmp_path, home, monkeypatch):
    """The home's ``standins`` folder is on the PATH ``denv`` builds
    (co-final-product-110-C2-2: the entry once read ``{{home}}/standins``,
    whose ``{<home>}`` folder never exists, so no child found what a test
    stood there): a claude stood in home/standins is the program the
    doctor's version read meets, through ``denv()``."""
    ns = dpf.deliverable_pr(tmp_path, monkeypatch)
    sup.standins(home, claude=sup.sh_standin_body("printf '2.1.400 (Claude Code)\\n'\n"))
    code, out, _err = sup.doctor(ns.root, "doctor", "--json", home=home,
                                 environ=denv(ns, home), tty=True)
    built = json.loads(out)
    line = sup.find_line(built, "machine.claude")
    assert line["status"] == "ok", line
    assert "2.1.400" in line["summary"], line["summary"]
