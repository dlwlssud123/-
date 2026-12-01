"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : U-01 소셜 로그인 완료 서비스 및 게이트웨이 추상화 구현
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
import secrets
from typing import Any, Callable, Optional

from .errors import TeamFlowError
from .models import (
    Account,
    AuthCallback,
    LoginContext,
    Session,
    SocialIdentity,
)
from .storage import InMemoryRepository
from .validators import current_kst, hash_secret


class SocialAuthGateway(ABC):
    """소셜 로그인 제공자별 응답 검증 세부 절차를 감추는 게이트웨이."""

    @abstractmethod
    def verify_callback(self, callback: AuthCallback) -> SocialIdentity:
        """콜백 응답을 검증하고 외부 계정 식별 정보를 반환한다."""


class SocialLoginService:
    """UC-01 / U-01: 소셜 로그인 콜백 검증, 계정 연결 및 세션 발급."""

    SESSION_TTL_HOURS = 12

    def __init__(
        self,
        repo: InMemoryRepository,
        gateway: SocialAuthGateway,
        clock: Callable[[], datetime] = current_kst,
    ) -> None:
        self._repo = repo
        self._gateway = gateway
        self._clock = clock

    def complete_login(
        self,
        callback: AuthCallback,
        login_context: Optional[LoginContext],
    ) -> dict[str, Any]:
        """소셜 인증 콜백을 검증해 내부 계정 연결 및 세션을 생성한다."""
        if callback.cancelled or callback.error == "access_denied":
            raise TeamFlowError("AUTH_CANCELLED", "Login cancelled by user.")
        self._consume_login_context(callback, login_context)
        identity = self._gateway.verify_callback(callback)
        now = self._clock()
        raw_session_id = secrets.token_urlsafe(32)
        session_hash = hash_secret(raw_session_id)
        with self._repo.transaction():
            account = self._get_or_create_account(identity)
            session = Session(
                session_id_hash=session_hash,
                account_id=account.account_id,
                expires_at=now + timedelta(hours=self.SESSION_TTL_HOURS),
            )
            self._repo.save_session(session)
        return {
            "account_id": account.account_id,
            "session_id_hash": session_hash,
            "cookie": {
                "name": "teamflow_session",
                "value": raw_session_id,
                "secure": True,
                "httponly": True,
            },
        }

    def _consume_login_context(
        self,
        callback: AuthCallback,
        login_context: Optional[LoginContext],
    ) -> None:
        """요청 연계 값, 브라우저, 만료 시각을 검증하고 1회만 소비한다."""
        now = self._clock()
        if login_context is None or login_context.used:
            raise TeamFlowError(
                "INVALID_AUTH_RESPONSE", "Login context unavailable."
            )
        if login_context.expires_at <= now:
            raise TeamFlowError(
                "INVALID_AUTH_RESPONSE", "Login context expired."
            )
        if callback.state_token != login_context.state_token:
            raise TeamFlowError(
                "INVALID_AUTH_RESPONSE", "State token mismatch."
            )
        if callback.browser_binding != login_context.browser_binding:
            raise TeamFlowError(
                "INVALID_AUTH_RESPONSE", "Browser binding mismatch."
            )
        login_context.used = True

    def _get_or_create_account(self, identity: SocialIdentity) -> Account:
        """(provider, subject) 기준 계정을 조회하거나 최초 1회 생성한다."""
        existing = self._repo.get_account_by_identity(
            identity.provider, identity.subject
        )
        if existing is not None:
            return existing
        account = Account(
            account_id=self._repo.next_id("acc"),
            provider=identity.provider,
            subject=identity.subject,
            display_name=identity.display_name,
        )
        return self._repo.save_account(account)
