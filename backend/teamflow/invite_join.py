"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : U-03 초대 코드로 프로젝트 참여 서비스 구현 (POL-02 반영)
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""

from datetime import datetime
from typing import Any, Callable, Optional

from .common import require_authenticated_actor
from .errors import TeamFlowError
from .models import Actor, Membership, Role
from .storage import InMemoryRepository
from .validators import current_kst, hash_secret, is_valid_invite_format


class InviteJoinService:
    """UC-03 / U-03: 12자리 초대 코드를 검증하여 프로젝트에 참여시킨다."""

    def __init__(
        self,
        repo: InMemoryRepository,
        clock: Callable[[], datetime] = current_kst,
    ) -> None:
        self._repo = repo
        self._clock = clock

    def join_project_by_invite(
        self,
        actor: Optional[Actor],
        code: str,
    ) -> dict[str, Any]:
        """유효한 초대 코드로 참여하거나 기존 소속 역할을 유지해 반환."""
        now = self._clock()
        verified_actor = require_authenticated_actor(self._repo, actor, now)
        if not is_valid_invite_format(code):
            raise TeamFlowError("INVALID_INVITE", "Invalid invite format.")
        code_digest = hash_secret(code)
        candidate = self._repo.get_invite_by_digest(code_digest)
        if candidate is None:
            raise TeamFlowError("INVALID_INVITE", "Invite code not found.")
        with self._repo.transaction():
            current = self._repo.get_project_invite(candidate.project_id)
            if (
                current is None
                or current.code_digest != code_digest
                or not current.is_usable(now)
            ):
                raise TeamFlowError(
                    "INVALID_INVITE", "Invite code expired or revoked."
                )
            existing = self._repo.get_membership(
                current.project_id, verified_actor.account_id
            )
            if existing is not None:
                return {
                    "project_id": current.project_id,
                    "role": existing.role.value,
                    "joined_new": False,
                }
            membership = Membership(
                project_id=current.project_id,
                account_id=verified_actor.account_id,
                role=Role.MEMBER,
            )
            self._repo.save_membership(membership)
        return {
            "project_id": current.project_id,
            "role": membership.role.value,
            "joined_new": True,
        }
