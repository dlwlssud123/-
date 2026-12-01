"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : 설계 대상 테스트 케이스 (TC-DES-01 ~ TC-DES-06, 인터페이스/원자성/멱등성)
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""

from datetime import timedelta
import pytest

from conftest import StubAuthGateway, issue_invite, login_test_user
from teamflow import (
    AuthCallback,
    InviteJoinService,
    LoginContext,
    ProjectCreationService,
    SocialIdentity,
    SocialLoginService,
    TaskCreationService,
    TaskDeletionService,
    TeamFlowError,
)


def test_tc_des_01_u01_context_single_use_and_gateway_fail(repo, clock):
    """TC-DES-01 (U-01 시퀀스): 게이트웨이 실패 및 문맥 재사용 차단."""
    gateway = StubAuthGateway()
    gateway.identities["ok-tok"] = SocialIdentity("google", "sub-1", "User")
    svc = SocialLoginService(repo, gateway, clock=clock)

    gateway.fail_with = "AUTH_PROVIDER_UNAVAILABLE"
    ctx = LoginContext("st1", "br1", clock() + timedelta(minutes=5))
    with pytest.raises(TeamFlowError) as err1:
        svc.complete_login(AuthCallback("google", "st1", "br1", "ok-tok"), ctx)
    assert err1.value.code == "AUTH_PROVIDER_UNAVAILABLE"
    assert len(repo._state["accounts"]) == 0
    assert len(repo._state["sessions"]) == 0

    gateway.fail_with = None
    with pytest.raises(TeamFlowError) as err2:
        svc.complete_login(AuthCallback("google", "st1", "br1", "ok-tok"), ctx)
    assert err2.value.code == "INVALID_AUTH_RESPONSE"


def test_tc_des_02_u02_project_membership_atomicity(repo, clock, monkeypatch):
    """TC-DES-02 (U-02 원자성): 소속 저장 실패 시 Project도 함께 롤백."""
    actor = login_test_user(repo, clock, "google", "u1", "Leader")
    svc = ProjectCreationService(repo, clock=clock)

    def fail_membership(_membership):
        raise RuntimeError("DB failure on membership")

    monkeypatch.setattr(repo, "save_membership", fail_membership)
    with pytest.raises(RuntimeError):
        svc.create_project(
            actor, {"name": "AtomicPrj", "end_date": "2026-12-31"}, "req-atom"
        )
    assert len(repo._state["projects"]) == 0
    assert len(repo._state["memberships"]) == 0


def test_tc_des_03_u03_leader_role_preserved_on_rejoin(repo, clock):
    """TC-DES-03 (U-03 역할 보존): 팀장의 초대 코드 재입력 시 LEADER 유지."""
    leader = login_test_user(repo, clock, "google", "l1", "Leader")
    prj = ProjectCreationService(repo, clock=clock).create_project(
        leader, {"name": "RoleKeep", "end_date": "2026-12-31"}, "req-rk"
    )
    issue_invite(
        repo, prj["project_id"], "KEEP12345678", clock() + timedelta(days=7)
    )
    res = InviteJoinService(repo, clock=clock).join_project_by_invite(
        leader, "KEEP12345678"
    )
    assert res["role"] == "LEADER"
    assert res["joined_new"] is False
    assert (
        repo.get_membership(prj["project_id"], leader.account_id).role.value
        == "LEADER"
    )


def test_tc_des_04_idempotency_reuse_and_conflict(repo, clock):
    """TC-DES-04 (U-02/U-04 멱등성): 동일 requestId 재사용 및 충돌 거부."""
    actor = login_test_user(repo, clock, "google", "u1", "User")
    prj_svc = ProjectCreationService(repo, clock=clock)

    first = prj_svc.create_project(
        actor, {"name": "Same", "end_date": "2026-12-31"}, "idem-1"
    )
    second = prj_svc.create_project(
        actor, {"name": "Same", "end_date": "2026-12-31"}, "idem-1"
    )
    assert first == second
    assert len(repo._state["projects"]) == 1

    with pytest.raises(TeamFlowError) as conflict:
        prj_svc.create_project(
            actor, {"name": "Other", "end_date": "2026-12-31"}, "idem-1"
        )
    assert conflict.value.code == "REQUEST_CONFLICT"


def test_tc_des_05_u04_task_and_activity_atomicity(repo, clock, monkeypatch):
    """TC-DES-05 (U-04 원자성): 활동 기록 저장 실패 시 업무 저장 롤백."""
    actor = login_test_user(repo, clock, "google", "u1", "User")
    prj = ProjectCreationService(repo, clock=clock).create_project(
        actor, {"name": "P", "end_date": "2026-12-31"}, "req-p"
    )
    task_svc = TaskCreationService(repo, clock=clock)

    def fail_activity(_entry):
        raise RuntimeError("Activity write error")

    monkeypatch.setattr(repo, "append_activity", fail_activity)
    with pytest.raises(RuntimeError):
        task_svc.create_task(
            actor, prj["project_id"], {"title": "ShouldRollback"}, "req-t"
        )
    assert len(repo._state["tasks"]) == 0
    assert len(repo._state["activities"]) == 0


def test_tc_des_06_u05_idempotent_state_transition(repo, clock):
    """TC-DES-06 (U-05 상태 전이): 이미 삭제된 업무 재삭제 시 활동 중복 방지."""
    leader = login_test_user(repo, clock, "google", "l1", "Leader")
    prj = ProjectCreationService(repo, clock=clock).create_project(
        leader, {"name": "P", "end_date": "2026-12-31"}, "req-p"
    )
    task = TaskCreationService(repo, clock=clock).create_task(
        leader, prj["project_id"], {"title": "T"}, "req-t"
    )
    del_svc = TaskDeletionService(repo, clock=clock)
    del_svc.delete_task(leader, prj["project_id"], task["task_id"], True, "d-1")
    count_after_first = len(repo.list_activities(prj["project_id"]))

    res2 = del_svc.delete_task(
        leader, prj["project_id"], task["task_id"], True, "d-2"
    )
    assert res2["deleted"] is True
    assert len(repo.list_activities(prj["project_id"])) == count_after_first
