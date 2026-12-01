"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : U-04 업무 생성 서비스 구현 (FR-10, FR-28, POL-03 반영)
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""

from datetime import datetime
from typing import Any, Callable, Optional

from .common import (
    lookup_idempotent_result,
    require_authenticated_actor,
    store_idempotent_result,
)
from .errors import TeamFlowError
from .models import ActivityEntry, Actor, Task, TaskStatus
from .storage import InMemoryRepository
from .validators import (
    current_kst,
    normalize_required_text,
    parse_calendar_date,
)


class TaskCreationService:
    """UC-04 / U-04: 소속 팀원 검증 및 입력 검증 후 대기 업무를 생성."""

    OPERATION = "CREATE_TASK"

    def __init__(
        self,
        repo: InMemoryRepository,
        clock: Callable[[], datetime] = current_kst,
    ) -> None:
        self._repo = repo
        self._clock = clock

    def create_task(
        self,
        actor: Optional[Actor],
        project_id: str,
        input_data: dict[str, Any],
        request_id: str,
    ) -> dict[str, Any]:
        """대기 상태의 업무와 생성 활동 이력을 같은 트랜잭션으로 저장."""
        now = self._clock()
        verified_actor = require_authenticated_actor(self._repo, actor, now)
        with self._repo.transaction():
            if not self._repo.get_membership(
                project_id, verified_actor.account_id
            ):
                raise TeamFlowError("NOT_FOUND", "Project not accessible.")
            title = normalize_required_text(
                input_data.get("title"), 1, 200, "title"
            )
            description = self._normalize_description(
                input_data.get("description", "")
            )
            due_date = self._parse_optional_due_date(
                input_data.get("due_date")
            )
            assignee_id = self._validate_optional_assignee(
                project_id, input_data.get("assignee_id")
            )
            payload = {
                "project_id": project_id,
                "title": title,
                "description": description,
                "assignee_id": assignee_id,
                "due_date": due_date.isoformat() if due_date else None,
            }
            cached = lookup_idempotent_result(
                self._repo,
                verified_actor.account_id,
                self.OPERATION,
                request_id,
                payload,
            )
            if cached is not None:
                return cached
            result = self._persist_task(
                verified_actor.account_id,
                project_id,
                title,
                description,
                assignee_id,
                due_date,
                now,
            )
            store_idempotent_result(
                self._repo,
                verified_actor.account_id,
                self.OPERATION,
                request_id,
                payload,
                result,
            )
        return result

    def _persist_task(
        self,
        actor_id: str,
        project_id: str,
        title: str,
        description: str,
        assignee_id: Optional[str],
        due_date: Any,
        now: datetime,
    ) -> dict[str, Any]:
        """업무와 생성 활동 이력을 생성해 저장한다."""
        task = Task(
            task_id=self._repo.next_id("tsk"),
            project_id=project_id,
            creator_id=actor_id,
            title=title,
            description=description,
            assignee_id=assignee_id,
            due_date=due_date,
            status=TaskStatus.WAITING,
        )
        self._repo.save_task(task)
        self._repo.append_activity(
            ActivityEntry(
                actor_id=actor_id,
                project_id=project_id,
                subject_id=task.task_id,
                subject_title=task.title,
                action="TASK_CREATED",
                occurred_at=now,
            )
        )
        return {
            "task_id": task.task_id,
            "project_id": task.project_id,
            "status": task.status.value,
            "title": task.title,
        }

    def _normalize_description(self, raw_desc: Any) -> str:
        """설명이 문자열인지 확인한다(빈 문자열 허용)."""
        if raw_desc is None:
            return ""
        if not isinstance(raw_desc, str):
            raise TeamFlowError("INVALID_INPUT", "description must be str.")
        return raw_desc

    def _parse_optional_due_date(self, raw_due_date: Any):
        """선택적 마감일을 검사한다."""
        if raw_due_date is None or raw_due_date == "":
            return None
        return parse_calendar_date(raw_due_date, "due_date")

    def _validate_optional_assignee(
        self, project_id: str, assignee_id: Any
    ) -> Optional[str]:
        """지정된 담당자가 같은 프로젝트 소속 팀원인지 확인한다."""
        if assignee_id is None or assignee_id == "":
            return None
        if not isinstance(assignee_id, str):
            raise TeamFlowError("INVALID_INPUT", "assignee_id invalid.")
        if self._repo.get_membership(project_id, assignee_id) is None:
            raise TeamFlowError(
                "INVALID_INPUT", "Assignee is not a project member."
            )
        return assignee_id
