"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : 서비스 계층 공통 인증 검사 및 멱등성 처리 헬퍼
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""

from datetime import datetime
from typing import Any, Optional

from .errors import TeamFlowError
from .models import Actor
from .storage import IdempotencyRecord, InMemoryRepository
from .validators import hash_request_payload


def require_authenticated_actor(
    repo: InMemoryRepository,
    actor: Optional[Actor],
    now: datetime,
) -> Actor:
    """요청자의 서버 세션 유효성을 검증한다(NFR-01, NFR-02)."""
    if actor is None:
        raise TeamFlowError("UNAUTHENTICATED", "Login session required.")
    session = repo.get_session(actor.session_id_hash)
    if session is None or not session.is_active(now):
        raise TeamFlowError("UNAUTHENTICATED", "Session is invalid.")
    if session.account_id != actor.account_id:
        raise TeamFlowError("UNAUTHENTICATED", "Session mismatch.")
    return actor


def lookup_idempotent_result(
    repo: InMemoryRepository,
    actor_id: str,
    operation: str,
    request_id: str,
    payload: dict[str, Any],
) -> Optional[dict[str, Any]]:
    """동일 요청 번호 재시도 여부를 확인하고 충돌 시 예외를 발생시킨다."""
    if not isinstance(request_id, str) or not request_id.strip():
        raise TeamFlowError("INVALID_INPUT", "request_id is required.")
    payload_hash = hash_request_payload(payload)
    existing = repo.get_idempotency(actor_id, operation, request_id)
    if existing is None:
        return None
    if existing.payload_hash != payload_hash:
        raise TeamFlowError(
            "REQUEST_CONFLICT",
            "Same request_id used with different payload.",
        )
    return dict(existing.result)


def store_idempotent_result(
    repo: InMemoryRepository,
    actor_id: str,
    operation: str,
    request_id: str,
    payload: dict[str, Any],
    result: dict[str, Any],
) -> None:
    """완료된 변경 요청의 해시와 결과를 저장한다."""
    record = IdempotencyRecord(
        actor_id=actor_id,
        operation=operation,
        request_id=request_id,
        payload_hash=hash_request_payload(payload),
        result=dict(result),
    )
    repo.save_idempotency(record)
