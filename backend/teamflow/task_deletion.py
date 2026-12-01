"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : U-05 업무 삭제 서비스 및 활성 업무/결과물/완료율 조회 연계 구현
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
from .models import ActivityEntry, Actor, Role
from .storage import InMemoryRepository
from .validators import calculate_completion_rate, current_kst


class TaskDeletionService:
    """UC-05 / U-05: 권한·확인 검증 후 논리 삭제 및 활동 기록 저장."""

    OPERATION = "DELETE_TASK"

    def __init__(
        self,
        repo: InMemoryRepository,
        clock: Callable[[], datetime] = current_kst,
    ) -> None:
        self._repo = repo
        self._clock = clock

    def delete_task(
        self,
        actor: Optional[Actor],
        project_id: str,
        task_id: str,
        confirmed: bool,
        request_id: str,
    ) -> dict[str, Any]:
        """팀장 또는 작성자 권한을 검사하고 논리 삭제를 수행한다."""
        now = self._clock()
        verified_actor = require_authenticated_actor(self._repo, actor, now)
        if confirmed is not True:
            raise TeamFlowError(
                "CONFIRMATION_REQUIRED", "Deletion confirmation required."
            )
        with self._repo.transaction():
            membership = self._repo.get_membership(
                project_id, verified_actor.account_id
            )
            if membership is None:
                raise TeamFlowError("NOT_FOUND", "Project not accessible.")
            task = self._repo.get_task(project_id, task_id)
            if task is None:
                raise TeamFlowError("NOT_FOUND", "Task not found.")
            is_leader = membership.role == Role.LEADER
            is_creator = task.creator_id == verified_actor.account_id
            if not (is_leader or is_creator):
                raise TeamFlowError(
                    "FORBIDDEN", "Only leader or creator can delete task."
                )
            payload = {
                "project_id": project_id,
                "task_id": task_id,
                "confirmed": True,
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
            result = self._apply_deletion(
                verified_actor.account_id, project_id, task, now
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

    def _apply_deletion(
        self,
        actor_id: str,
        project_id: str,
        task: Any,
        now: datetime,
    ) -> dict[str, Any]:
        """미삭제 업무에만 논리 삭제와 삭제 활동 기록을 반영한다."""
        if not task.is_deleted:
            task.mark_deleted(now)
            self._repo.save_task(task)
            self._repo.append_activity(
                ActivityEntry(
                    actor_id=actor_id,
                    project_id=project_id,
                    subject_id=task.task_id,
                    subject_title=task.title,
                    action="TASK_DELETED",
                    occurred_at=now,
                )
            )
        return {
            "task_id": task.task_id,
            "project_id": project_id,
            "deleted": True,
        }


class TaskQueryService:
    """U-05와 연계된 활성 업무·결과물 접근 통제 및 완료율 집계 조회."""

    def __init__(
        self,
        repo: InMemoryRepository,
        clock: Callable[[], datetime] = current_kst,
    ) -> None:
        self._repo = repo
        self._clock = clock

    def get_active_task_detail(
        self,
        actor: Optional[Actor],
        project_id: str,
        task_id: str,
    ):
        """소속 팀원에게만 삭제되지 않은 업무 상세를 반환한다."""
        verified_actor = require_authenticated_actor(
            self._repo, actor, self._clock()
        )
        if not self._repo.get_membership(
            project_id, verified_actor.account_id
        ):
            raise TeamFlowError("NOT_FOUND", "Project not accessible.")
        task = self._repo.get_task(project_id, task_id)
        if task is None or task.is_deleted:
            raise TeamFlowError("NOT_FOUND", "Task not found.")
        return task

    def list_task_artifacts(
        self,
        actor: Optional[Actor],
        project_id: str,
        task_id: str,
    ):
        """삭제된 업무 및 타 프로젝트 요청의 결과물 접근을 차단한다."""
        verified_actor = require_authenticated_actor(
            self._repo, actor, self._clock()
        )
        if not self._repo.get_membership(
            project_id, verified_actor.account_id
        ):
            raise TeamFlowError("NOT_FOUND", "Project not accessible.")
        return self._repo.list_active_artifacts(project_id, task_id)

    def get_project_progress(
        self,
        actor: Optional[Actor],
        project_id: str,
    ) -> dict[str, Any]:
        """삭제되지 않은 활성 업무 기준으로 완료율을 집계한다(POL-06)."""
        verified_actor = require_authenticated_actor(
            self._repo, actor, self._clock()
        )
        if not self._repo.get_membership(
            project_id, verified_actor.account_id
        ):
            raise TeamFlowError("NOT_FOUND", "Project not accessible.")
        active_tasks = self._repo.list_active_tasks(project_id)
        return calculate_completion_rate(active_tasks)
