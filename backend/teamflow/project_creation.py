"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : U-02 프로젝트 생성 서비스 구현 (프로젝트 및 팀장 소속 원자적 저장)
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""

from datetime import datetime
from typing import Any, Callable, Optional

from .common import (
    lookup_idempotent_result,
    require_authenticated_actor,
    store_idempotent_result,
)
from .models import Actor, Membership, Project, Role
from .storage import InMemoryRepository
from .validators import (
    current_kst,
    normalize_required_text,
    parse_calendar_date,
)


class ProjectCreationService:
    """UC-02 / U-02: 프로젝트와 생성자의 팀장 소속을 함께 생성한다."""

    OPERATION = "CREATE_PROJECT"

    def __init__(
        self,
        repo: InMemoryRepository,
        clock: Callable[[], datetime] = current_kst,
    ) -> None:
        self._repo = repo
        self._clock = clock

    def create_project(
        self,
        actor: Optional[Actor],
        input_data: dict[str, Any],
        request_id: str,
    ) -> dict[str, Any]:
        """입력 검증 후 Project와 LEADER Membership을 원자적으로 저장."""
        verified_actor = require_authenticated_actor(
            self._repo, actor, self._clock()
        )
        name = normalize_required_text(
            input_data.get("name"), 1, 100, "name"
        )
        end_date = parse_calendar_date(
            input_data.get("end_date"), "end_date"
        )
        payload = {"name": name, "end_date": end_date.isoformat()}
        with self._repo.transaction():
            cached = lookup_idempotent_result(
                self._repo,
                verified_actor.account_id,
                self.OPERATION,
                request_id,
                payload,
            )
            if cached is not None:
                return cached
            project = Project(
                project_id=self._repo.next_id("prj"),
                name=name,
                end_date=end_date,
            )
            self._repo.save_project(project)
            membership = Membership(
                project_id=project.project_id,
                account_id=verified_actor.account_id,
                role=Role.LEADER,
            )
            self._repo.save_membership(membership)
            result = {
                "project_id": project.project_id,
                "name": project.name,
                "end_date": project.end_date.isoformat(),
                "role": membership.role.value,
            }
            store_idempotent_result(
                self._repo,
                verified_actor.account_id,
                self.OPERATION,
                request_id,
                payload,
                result,
            )
        return result
