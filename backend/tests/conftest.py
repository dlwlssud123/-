"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : TeamFlow 테스트 공통 픽스처 및 테스트용 스텁 게이트웨이 정의
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""

from datetime import datetime, timedelta
from pathlib import Path
import sys
from typing import Callable

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from teamflow import (  # noqa: E402
    Actor,
    AuthCallback,
    InMemoryRepository,
    InviteCode,
    LoginContext,
    SocialAuthGateway,
    SocialIdentity,
    SocialLoginService,
    TeamFlowError,
)
from teamflow.validators import KST, hash_secret  # noqa: E402


class FakeClock:
    """결정적 시간 제어를 위한 테스트 시계."""

    def __init__(self, initial: datetime) -> None:
        self.now = initial

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **kwargs) -> datetime:
        self.now = self.now + timedelta(**kwargs)
        return self.now


class StubAuthGateway(SocialAuthGateway):
    """외부 소셜 제공자 응답을 모사하는 테스트용 게이트웨이."""

    def __init__(self) -> None:
        self.identities: dict[str, SocialIdentity] = {}
        self.fail_with: str | None = None

    def verify_callback(self, callback: AuthCallback) -> SocialIdentity:
        if self.fail_with is not None:
            raise TeamFlowError(self.fail_with, "Gateway error.")
        identity = self.identities.get(callback.token)
        if identity is None:
            raise TeamFlowError(
                "INVALID_AUTH_RESPONSE", "Invalid token."
            )
        return identity


def login_test_user(
    repo: InMemoryRepository,
    clock: Callable[[], datetime],
    provider: str,
    subject: str,
    display_name: str,
) -> Actor:
    """테스트 사용자 계정을 로그인시키고 Actor 문맥을 반환한다."""
    gateway = StubAuthGateway()
    token = f"tok-{provider}-{subject}"
    gateway.identities[token] = SocialIdentity(
        provider=provider,
        subject=subject,
        display_name=display_name,
    )
    svc = SocialLoginService(repo, gateway, clock=clock)
    ctx = LoginContext(
        state_token=f"st-{subject}",
        browser_binding=f"br-{subject}",
        expires_at=clock() + timedelta(minutes=5),
    )
    cb = AuthCallback(
        provider=provider,
        state_token=ctx.state_token,
        browser_binding=ctx.browser_binding,
        token=token,
    )
    res = svc.complete_login(cb, ctx)
    return Actor(
        account_id=res["account_id"],
        session_id_hash=res["session_id_hash"],
    )


def issue_invite(
    repo: InMemoryRepository,
    project_id: str,
    raw_code: str,
    expires_at: datetime,
) -> InviteCode:
    """FR-07 대용 테스트 데이터: 유효한 프로젝트 초대 코드를 등록한다."""
    invite = InviteCode(
        project_id=project_id,
        code_digest=hash_secret(raw_code),
        expires_at=expires_at,
    )
    return repo.save_invite(invite)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(datetime(2026, 12, 1, 10, 0, tzinfo=KST))


@pytest.fixture
def repo() -> InMemoryRepository:
    return InMemoryRepository()
