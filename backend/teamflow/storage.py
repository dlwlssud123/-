"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : 데이터 계층 추상화 및 트랜잭션 롤백 지원 인메모리 저장소 구현
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""

from contextlib import contextmanager
import copy
from dataclasses import dataclass
from threading import RLock
from typing import Any, Iterator, Optional
import uuid

from .errors import TeamFlowError
from .models import (
    Account,
    ActivityEntry,
    InviteCode,
    Membership,
    Project,
    ResultArtifact,
    Session,
    Task,
)


@dataclass
class IdempotencyRecord:
    """동일 요청 번호 재시도 판정을 위한 저장 레코드."""

    actor_id: str
    operation: str
    request_id: str
    payload_hash: str
    result: dict[str, Any]


class InMemoryRepository:
    """트랜잭션 스냅샷 롤백과 유일성 제약을 지원하는 저장소."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._state: dict[str, Any] = {
            "accounts": {},
            "sessions": {},
            "projects": {},
            "memberships": {},
            "invites": {},
            "tasks": {},
            "artifacts": {},
            "activities": [],
            "idempotency": {},
        }

    def next_id(self, prefix: str) -> str:
        """엔티티 식별자를 생성한다."""
        return f"{prefix}-{uuid.uuid4().hex[:12]}"

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """원자적 변경을 보장하며 예외 발생 시 이전 상태로 롤백한다."""
        with self._lock:
            snapshot = copy.deepcopy(self._state)
            try:
                yield
            except Exception:
                self._state = snapshot
                raise

    def get_account_by_identity(
        self, provider: str, subject: str
    ) -> Optional[Account]:
        """제공자와 식별자 조합으로 계정을 조회한다."""
        for acc in self._state["accounts"].values():
            if acc.provider == provider and acc.subject == subject:
                return acc
        return None

    def save_account(self, account: Account) -> Account:
        """(provider, subject) 유일성을 보장하며 계정을 저장한다."""
        existing = self.get_account_by_identity(
            account.provider, account.subject
        )
        if existing and existing.account_id != account.account_id:
            return existing
        self._state["accounts"][account.account_id] = account
        return account

    def save_session(self, session: Session) -> Session:
        """세션을 저장한다."""
        self._state["sessions"][session.session_id_hash] = session
        return session

    def get_session(self, session_id_hash: str) -> Optional[Session]:
        """세션 해시로 세션을 조회한다."""
        return self._state["sessions"].get(session_id_hash)

    def save_project(self, project: Project) -> Project:
        """프로젝트를 저장한다."""
        self._state["projects"][project.project_id] = project
        return project

    def get_project(self, project_id: str) -> Optional[Project]:
        """프로젝트를 조회한다."""
        return self._state["projects"].get(project_id)

    def save_membership(self, membership: Membership) -> Membership:
        """(project_id, account_id) 유일 키로 소속을 저장한다."""
        key = (membership.project_id, membership.account_id)
        self._state["memberships"][key] = membership
        return membership

    def get_membership(
        self, project_id: str, account_id: str
    ) -> Optional[Membership]:
        """프로젝트와 사용자 소속 정보를 조회한다."""
        return self._state["memberships"].get((project_id, account_id))

    def save_invite(self, invite: InviteCode) -> InviteCode:
        """프로젝트의 현재 초대 코드를 저장한다."""
        self._state["invites"][invite.project_id] = invite
        return invite

    def get_invite_by_digest(self, code_digest: str) -> Optional[InviteCode]:
        """코드 해시로 후보 초대 코드를 조회한다."""
        for invite in self._state["invites"].values():
            if invite.code_digest == code_digest:
                return invite
        return None

    def get_project_invite(self, project_id: str) -> Optional[InviteCode]:
        """프로젝트의 현재 초대 코드를 조회한다."""
        return self._state["invites"].get(project_id)

    def save_task(self, task: Task) -> Task:
        """업무를 저장한다."""
        self._state["tasks"][task.task_id] = task
        return task

    def get_task(self, project_id: str, task_id: str) -> Optional[Task]:
        """프로젝트와 업무 ID가 함께 일치하는 업무를 조회한다."""
        task = self._state["tasks"].get(task_id)
        if task is None or task.project_id != project_id:
            return None
        return task

    def list_active_tasks(self, project_id: str) -> list[Task]:
        """삭제되지 않은 프로젝트 업무 목록을 반환한다."""
        return [
            t
            for t in self._state["tasks"].values()
            if t.project_id == project_id and not t.is_deleted
        ]

    def save_artifact(self, artifact: ResultArtifact) -> ResultArtifact:
        """업무 결과물을 저장한다."""
        self._state["artifacts"][artifact.artifact_id] = artifact
        return artifact

    def list_active_artifacts(
        self, project_id: str, task_id: str
    ) -> list[ResultArtifact]:
        """활성 업무에 속한 결과물 목록을 반환하며 삭제 시 차단한다."""
        task = self.get_task(project_id, task_id)
        if task is None or task.is_deleted:
            raise TeamFlowError("NOT_FOUND", "Task is unavailable.")
        return [
            art
            for art in self._state["artifacts"].values()
            if art.task_id == task_id
        ]

    def append_activity(self, entry: ActivityEntry) -> ActivityEntry:
        """활동 이력을 추가한다."""
        self._state["activities"].append(entry)
        return entry

    def list_activities(self, project_id: str) -> list[ActivityEntry]:
        """프로젝트 활동 이력을 최신순으로 반환한다."""
        items = [
            e
            for e in self._state["activities"]
            if e.project_id == project_id
        ]
        return list(reversed(items))

    def get_idempotency(
        self, actor_id: str, operation: str, request_id: str
    ) -> Optional[IdempotencyRecord]:
        """완료된 동일 요청 번호 기록을 조회한다."""
        return self._state["idempotency"].get(
            (actor_id, operation, request_id)
        )

    def save_idempotency(self, record: IdempotencyRecord) -> None:
        """요청 번호 처리 결과를 저장한다."""
        key = (record.actor_id, record.operation, record.request_id)
        self._state["idempotency"][key] = record
