"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : 요구사항 대상 테스트 케이스 (TC-REQ-01 ~ TC-REQ-07, 블랙박스 기법)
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
    ResultArtifact,
    SocialIdentity,
    SocialLoginService,
    TaskCreationService,
    TaskDeletionService,
    TaskQueryService,
    TaskStatus,
    TeamFlowError,
)


def test_tc_req_01_social_login_and_no_duplicate_account(repo, clock):
    """TC-REQ-01 (FR-01, FR-02): 로그인/취소 및 재로그인 중복 방지."""
    gateway = StubAuthGateway()
    gateway.identities["t1"] = SocialIdentity("google", "sub-1", "Kim")
    gateway.identities["t2"] = SocialIdentity("google", "sub-1", "Kim2")
    svc = SocialLoginService(repo, gateway, clock=clock)

    cancel_cb = AuthCallback("google", "s0", "b0", cancelled=True)
    with pytest.raises(TeamFlowError) as err:
        svc.complete_login(cancel_cb, None)
    assert err.value.code == "AUTH_CANCELLED"

    ctx1 = LoginContext("s1", "b1", clock() + timedelta(minutes=5))
    res1 = svc.complete_login(AuthCallback("google", "s1", "b1", "t1"), ctx1)
    ctx2 = LoginContext("s2", "b2", clock() + timedelta(minutes=5))
    res2 = svc.complete_login(AuthCallback("google", "s2", "b2", "t2"), ctx2)

    assert res1["account_id"] == res2["account_id"]
    assert len(repo._state["accounts"]) == 1


@pytest.mark.parametrize(
    "name,end_date,expected_ok",
    [
        ("", "2026-12-31", False),
        ("   ", "2026-12-31", False),
        ("A", "2026-12-31", True),
        ("X" * 100, "2026-12-31", True),
        ("X" * 101, "2026-12-31", False),
        ("TeamFlow", "2026-02-30", False),
    ],
)
def test_tc_req_02_project_name_bva_and_date(
    repo, clock, name, end_date, expected_ok
):
    """TC-REQ-02 (FR-04, POL-03): 프로젝트명 BVA 및 날짜 유효성."""
    actor = login_test_user(repo, clock, "google", "u1", "Leader")
    svc = ProjectCreationService(repo, clock=clock)
    if expected_ok:
        res = svc.create_project(
            actor, {"name": name, "end_date": end_date}, "req-p1"
        )
        assert res["role"] == "LEADER"
    else:
        with pytest.raises(TeamFlowError) as err:
            svc.create_project(
                actor, {"name": name, "end_date": end_date}, "req-p1"
            )
        assert err.value.code == "INVALID_INPUT"


def test_tc_req_03_invite_code_format_expiry_and_revoke(repo, clock):
    """TC-REQ-03 (FR-08, POL-02): 초대 코드 형식·만료·폐기 검증."""
    leader = login_test_user(repo, clock, "google", "l1", "Leader")
    member = login_test_user(repo, clock, "google", "m1", "Member")
    prj = ProjectCreationService(repo, clock=clock).create_project(
        leader, {"name": "SE", "end_date": "2026-12-20"}, "req-1"
    )
    join_svc = InviteJoinService(repo, clock=clock)

    for bad in ["SHORT123", "TOO_LONG_1234", "AB12CD34EF!@"]:
        with pytest.raises(TeamFlowError) as err:
            join_svc.join_project_by_invite(member, bad)
        assert err.value.code == "INVALID_INVITE"

    old_code = "OLD123456789"
    issue_invite(repo, prj["project_id"], old_code, clock() + timedelta(days=7))
    new_code = "NEW123456789"
    issue_invite(repo, prj["project_id"], new_code, clock() + timedelta(days=7))

    with pytest.raises(TeamFlowError):
        join_svc.join_project_by_invite(member, old_code)

    joined = join_svc.join_project_by_invite(member, new_code)
    assert joined == {
        "project_id": prj["project_id"],
        "role": "MEMBER",
        "joined_new": True,
    }
    clock.advance(days=7, seconds=1)
    other = login_test_user(repo, clock, "google", "m2", "Member2")
    with pytest.raises(TeamFlowError) as err:
        join_svc.join_project_by_invite(other, new_code)
    assert err.value.code == "INVALID_INVITE"


def test_tc_req_04_task_creation_bva_and_cross_project(repo, clock):
    """TC-REQ-04 (FR-10, POL-03): 업무 제목 BVA·미지정·타 프로젝트 차단."""
    u1 = login_test_user(repo, clock, "google", "u1", "U1")
    u2 = login_test_user(repo, clock, "google", "u2", "U2")
    prj = ProjectCreationService(repo, clock=clock).create_project(
        u1, {"name": "P1", "end_date": "2026-12-20"}, "req-p"
    )
    svc = TaskCreationService(repo, clock=clock)

    res = svc.create_task(u1, prj["project_id"], {"title": "A"}, "req-t1")
    assert res["status"] == TaskStatus.WAITING.value

    res200 = svc.create_task(
        u1, prj["project_id"], {"title": "T" * 200}, "req-t2"
    )
    assert len(res200["title"]) == 200

    for bad_title in ["   ", "T" * 201]:
        with pytest.raises(TeamFlowError) as err:
            svc.create_task(
                u1, prj["project_id"], {"title": bad_title}, "req-bad"
            )
        assert err.value.code == "INVALID_INPUT"

    with pytest.raises(TeamFlowError) as err:
        svc.create_task(
            u1,
            prj["project_id"],
            {"title": "Valid", "assignee_id": u2.account_id},
            "req-cross",
        )
    assert err.value.code == "INVALID_INPUT"


def test_tc_req_05_task_deletion_permissions_and_confirm(repo, clock):
    """TC-REQ-05 (FR-31, NFR-01): 삭제 권한, 확인 취소, 미소속 차단."""
    leader = login_test_user(repo, clock, "google", "l1", "Leader")
    creator = login_test_user(repo, clock, "google", "m1", "Creator")
    peer = login_test_user(repo, clock, "google", "m2", "Peer")
    outsider = login_test_user(repo, clock, "google", "o1", "Outsider")

    prj = ProjectCreationService(repo, clock=clock).create_project(
        leader, {"name": "P", "end_date": "2026-12-20"}, "req-p"
    )
    issue_invite(repo, prj["project_id"], "CODE12345678", clock() + timedelta(days=7))
    InviteJoinService(repo, clock=clock).join_project_by_invite(
        creator, "CODE12345678"
    )
    InviteJoinService(repo, clock=clock).join_project_by_invite(
        peer, "CODE12345678"
    )

    t1 = TaskCreationService(repo, clock=clock).create_task(
        creator, prj["project_id"], {"title": "Task1"}, "req-t1"
    )
    del_svc = TaskDeletionService(repo, clock=clock)

    with pytest.raises(TeamFlowError) as e1:
        del_svc.delete_task(creator, prj["project_id"], t1["task_id"], False, "d1")
    assert e1.value.code == "CONFIRMATION_REQUIRED"

    with pytest.raises(TeamFlowError) as e2:
        del_svc.delete_task(peer, prj["project_id"], t1["task_id"], True, "d2")
    assert e2.value.code == "FORBIDDEN"

    with pytest.raises(TeamFlowError) as e3:
        del_svc.delete_task(outsider, prj["project_id"], t1["task_id"], True, "d3")
    assert e3.value.code == "NOT_FOUND"

    ok = del_svc.delete_task(
        leader, prj["project_id"], t1["task_id"], True, "d4"
    )
    assert ok["deleted"] is True


def test_tc_req_06_deletion_effects_artifacts_activity_progress(repo, clock):
    """TC-REQ-06 (FR-26~30, POL-06): 삭제 후 결과물 차단 및 완료율."""
    leader = login_test_user(repo, clock, "google", "l1", "Leader")
    prj = ProjectCreationService(repo, clock=clock).create_project(
        leader, {"name": "P", "end_date": "2026-12-20"}, "req-p"
    )
    t_svc = TaskCreationService(repo, clock=clock)
    tasks = [
        t_svc.create_task(leader, prj["project_id"], {"title": f"T{i}"}, f"r{i}")
        for i in range(4)
    ]
    done_task = repo.get_task(prj["project_id"], tasks[0]["task_id"])
    done_task.status = TaskStatus.DONE
    repo.save_task(done_task)
    repo.save_artifact(
        ResultArtifact("art-1", done_task.task_id, "FILE", "/private/a.pdf", 10)
    )

    q_svc = TaskQueryService(repo, clock=clock)
    assert q_svc.get_project_progress(leader, prj["project_id"])["rate"] == 25.0

    TaskDeletionService(repo, clock=clock).delete_task(
        leader, prj["project_id"], done_task.task_id, True, "del-done"
    )
    assert q_svc.get_project_progress(leader, prj["project_id"])["rate"] == 0.0
    with pytest.raises(TeamFlowError) as e_art:
        q_svc.list_task_artifacts(leader, prj["project_id"], done_task.task_id)
    assert e_art.value.code == "NOT_FOUND"

    acts = repo.list_activities(prj["project_id"])
    assert acts[0].action == "TASK_DELETED"
    assert acts[0].subject_title == "T0"


def test_tc_req_07_cookie_flags_and_no_secret_exposure(repo, clock):
    """TC-REQ-07 (NFR-02, NFR-11): 보호된 쿠키 및 토큰 미노출 확인."""
    gateway = StubAuthGateway()
    gateway.identities["secret-provider-tok"] = SocialIdentity(
        "naver", "nv-99", "Lee"
    )
    svc = SocialLoginService(repo, gateway, clock=clock)
    ctx = LoginContext("st-99", "br-99", clock() + timedelta(minutes=5))
    res = svc.complete_login(
        AuthCallback("naver", "st-99", "br-99", "secret-provider-tok"), ctx
    )
    assert res["cookie"]["secure"] is True
    assert res["cookie"]["httponly"] is True
    assert "secret-provider-tok" not in str(res)
