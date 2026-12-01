"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : 구현 대상 테스트 케이스 (TC-IMP-01 ~ TC-IMP-06, 화이트박스 커버리지)
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""

from datetime import date, datetime, timedelta
import pytest

from conftest import StubAuthGateway, issue_invite, login_test_user
from teamflow import (
    Actor,
    AuthCallback,
    InviteJoinService,
    LoginContext,
    ProjectCreationService,
    SocialIdentity,
    SocialLoginService,
    TaskCreationService,
    TaskDeletionService,
    TaskQueryService,
    TeamFlowError,
)
from teamflow.validators import (
    KST,
    calculate_completion_rate,
    is_valid_invite_format,
    normalize_required_text,
    parse_calendar_date,
)


def test_tc_imp_01_social_login_branch_and_conditions(repo, clock):
    """TC-IMP-01 (U-01 분기/조건): 취소 및 loginContext 모든 실패 분기."""
    svc = SocialLoginService(repo, StubAuthGateway(), clock=clock)

    denied = AuthCallback("google", "s", "b", error="access_denied")
    with pytest.raises(TeamFlowError) as e_denied:
        svc.complete_login(denied, None)
    assert e_denied.value.code == "AUTH_CANCELLED"

    used_ctx = LoginContext("s", "b", clock() + timedelta(minutes=1), used=True)
    expired_ctx = LoginContext("s", "b", clock())
    valid_ctx = LoginContext("s", "b", clock() + timedelta(minutes=1))

    cases = [
        (AuthCallback("google", "s", "b", "t"), used_ctx),
        (AuthCallback("google", "s", "b", "t"), expired_ctx),
        (AuthCallback("google", "wrong", "b", "t"), valid_ctx),
        (AuthCallback("google", "s", "wrong", "t"), valid_ctx),
    ]
    for cb, ctx in cases:
        with pytest.raises(TeamFlowError) as err:
            svc.complete_login(cb, ctx)
        assert err.value.code == "INVALID_AUTH_RESPONSE"


def test_tc_imp_02_actor_session_validation_branches(repo, clock):
    """TC-IMP-02 (common.py 분기): 세션 없음/폐기/만료/불일치 분기 커버."""
    svc = ProjectCreationService(repo, clock=clock)
    with pytest.raises(TeamFlowError) as e_none:
        svc.create_project(None, {"name": "P", "end_date": "2026-12-31"}, "r1")
    assert e_none.value.code == "UNAUTHENTICATED"

    actor = login_test_user(repo, clock, "google", "u1", "User")
    mismatch = Actor(account_id="acc-other", session_id_hash=actor.session_id_hash)
    with pytest.raises(TeamFlowError) as e_mis:
        svc.create_project(mismatch, {"name": "P", "end_date": "2026-12-31"}, "r2")
    assert e_mis.value.code == "UNAUTHENTICATED"

    sess = repo.get_session(actor.session_id_hash)
    sess.revoked = True
    with pytest.raises(TeamFlowError) as e_rev:
        svc.create_project(actor, {"name": "P", "end_date": "2026-12-31"}, "r3")
    assert e_rev.value.code == "UNAUTHENTICATED"


def test_tc_imp_03_validators_type_and_empty_branches():
    """TC-IMP-03 (validators.py 분기): 타입, 날짜, 빈 목록 완료율 분기."""
    with pytest.raises(TeamFlowError):
        normalize_required_text(123, 1, 10, "name")
    with pytest.raises(TeamFlowError):
        parse_calendar_date(datetime(2026, 12, 1, tzinfo=KST), "end_date")
    with pytest.raises(TeamFlowError):
        parse_calendar_date(999, "end_date")
    assert parse_calendar_date(date(2026, 12, 1), "d") == date(2026, 12, 1)
    assert is_valid_invite_format(123456789012) is False
    empty_prog = calculate_completion_rate([])
    assert empty_prog["rate"] == 0.0
    assert empty_prog["empty_label"] == "등록된 업무 없음"


def test_tc_imp_04_invite_join_multiple_conditions(repo, clock):
    """TC-IMP-04 (U-03 다중 조건): 미등록/폐기/만료 코드 조건 분기."""
    leader = login_test_user(repo, clock, "google", "l1", "Leader")
    member = login_test_user(repo, clock, "google", "m1", "Member")
    prj = ProjectCreationService(repo, clock=clock).create_project(
        leader, {"name": "P", "end_date": "2026-12-31"}, "r1"
    )
    join_svc = InviteJoinService(repo, clock=clock)

    with pytest.raises(TeamFlowError):
        join_svc.join_project_by_invite(member, "UNKN12345678")

    inv = issue_invite(
        repo, prj["project_id"], "REVK12345678", clock() + timedelta(days=1)
    )
    inv.revoked_at = clock()
    repo.save_invite(inv)
    with pytest.raises(TeamFlowError) as err:
        join_svc.join_project_by_invite(member, "REVK12345678")
    assert err.value.code == "INVALID_INVITE"


def test_tc_imp_05_task_creation_optional_and_error_branches(repo, clock):
    """TC-IMP-05 (U-04 분기): 설명/마감일/담당자/requestId 예외 분기."""
    actor = login_test_user(repo, clock, "google", "u1", "User")
    prj = ProjectCreationService(repo, clock=clock).create_project(
        actor, {"name": "P", "end_date": "2026-12-31"}, "r1"
    )
    svc = TaskCreationService(repo, clock=clock)

    with pytest.raises(TeamFlowError) as e_nf:
        svc.create_task(actor, "prj-none", {"title": "T"}, "req-1")
    assert e_nf.value.code == "NOT_FOUND"

    with pytest.raises(TeamFlowError):
        svc.create_task(
            actor, prj["project_id"], {"title": "T", "description": 123}, "req-2"
        )
    with pytest.raises(TeamFlowError):
        svc.create_task(
            actor, prj["project_id"], {"title": "T", "assignee_id": 123}, "req-3"
        )
    with pytest.raises(TeamFlowError):
        svc.create_task(actor, prj["project_id"], {"title": "T"}, "   ")

    ok = svc.create_task(
        actor,
        prj["project_id"],
        {"title": "Valid", "description": None, "due_date": ""},
        "req-4",
    )
    assert ok["status"] == "WAITING"


def test_tc_imp_06_task_deletion_mcc_and_query_branches(repo, clock):
    """TC-IMP-06 (U-05 MCC): (is_leader, is_creator) 4조합 및 조회 분기."""
    leader = login_test_user(repo, clock, "google", "l1", "Leader")
    m1 = login_test_user(repo, clock, "google", "m1", "M1")
    m2 = login_test_user(repo, clock, "google", "m2", "M2")
    outsider = login_test_user(repo, clock, "google", "o1", "Out")

    prj = ProjectCreationService(repo, clock=clock).create_project(
        leader, {"name": "P", "end_date": "2026-12-31"}, "r1"
    )
    issue_invite(repo, prj["project_id"], "JOIN12345678", clock() + timedelta(days=7))
    InviteJoinService(repo, clock=clock).join_project_by_invite(m1, "JOIN12345678")
    InviteJoinService(repo, clock=clock).join_project_by_invite(m2, "JOIN12345678")

    t_svc = TaskCreationService(repo, clock=clock)
    t_lead = t_svc.create_task(leader, prj["project_id"], {"title": "TL"}, "tl")
    t_m1_a = t_svc.create_task(m1, prj["project_id"], {"title": "TM1A"}, "m1a")
    t_m1_b = t_svc.create_task(m1, prj["project_id"], {"title": "TM1B"}, "m1b")

    d_svc = TaskDeletionService(repo, clock=clock)
    q_svc = TaskQueryService(repo, clock=clock)

    assert d_svc.delete_task(leader, prj["project_id"], t_lead["task_id"], True, "d1")["deleted"]  # T,T
    assert d_svc.delete_task(leader, prj["project_id"], t_m1_a["task_id"], True, "d2")["deleted"]  # T,F
    assert d_svc.delete_task(m1, prj["project_id"], t_m1_b["task_id"], True, "d3")["deleted"]      # F,T
    t_m1_c = t_svc.create_task(m1, prj["project_id"], {"title": "TM1C"}, "m1c")
    with pytest.raises(TeamFlowError) as e_ff:
        d_svc.delete_task(m2, prj["project_id"], t_m1_c["task_id"], True, "d4")                    # F,F
    assert e_ff.value.code == "FORBIDDEN"

    with pytest.raises(TeamFlowError) as e_missing:
        d_svc.delete_task(leader, prj["project_id"], "tsk-none", True, "d5")
    assert e_missing.value.code == "NOT_FOUND"

    assert q_svc.get_active_task_detail(m1, prj["project_id"], t_m1_c["task_id"]).title == "TM1C"
    for fn in [
        lambda: q_svc.get_active_task_detail(outsider, prj["project_id"], t_m1_c["task_id"]),
        lambda: q_svc.get_active_task_detail(m1, prj["project_id"], t_lead["task_id"]),
        lambda: q_svc.list_task_artifacts(outsider, prj["project_id"], t_m1_c["task_id"]),
        lambda: q_svc.get_project_progress(outsider, prj["project_id"]),
    ]:
        with pytest.raises(TeamFlowError) as err:
            fn()
        assert err.value.code == "NOT_FOUND"
