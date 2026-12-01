"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : TeamFlow 도메인 엔티티 및 열거형 정의 (과제 3 구조 모델 반영)
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Optional


class Role(str, Enum):
    """프로젝트 내 사용자 권한 역할."""

    LEADER = "LEADER"
    MEMBER = "MEMBER"


class TaskStatus(str, Enum):
    """업무 진행 상태 (POL-01)."""

    WAITING = "WAITING"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"


@dataclass
class Account:
    """외부 소셜 제공자와 연결된 내부 사용자 계정."""

    account_id: str
    provider: str
    subject: str
    display_name: str


@dataclass
class Session:
    """로그인 세션 정보 (해시 ID 및 만료 시각)."""

    session_id_hash: str
    account_id: str
    expires_at: datetime
    revoked: bool = False

    def is_active(self, now: datetime) -> bool:
        """세션이 폐기되지 않았고 만료 전인지 확인한다."""
        return (not self.revoked) and (self.expires_at > now)


@dataclass
class LoginContext:
    """소셜 로그인 요청 연계 문맥 (일회성 소비)."""

    state_token: str
    browser_binding: str
    expires_at: datetime
    used: bool = False


@dataclass
class AuthCallback:
    """소셜 로그인 제공자로부터 전달된 콜백 입력."""

    provider: str
    state_token: str
    browser_binding: str
    token: str = ""
    cancelled: bool = False
    error: Optional[str] = None


@dataclass
class SocialIdentity:
    """소셜 게이트웨이가 검증한 외부 계정 식별 정보."""

    provider: str
    subject: str
    display_name: str


@dataclass
class Actor:
    """서버 세션에서 식별된 요청 주체 문맥."""

    account_id: str
    session_id_hash: str


@dataclass
class Project:
    """팀 협업 프로젝트 엔티티."""

    project_id: str
    name: str
    end_date: date


@dataclass
class Membership:
    """사용자와 프로젝트의 다대다 소속 및 권한 관계."""

    project_id: str
    account_id: str
    role: Role
    work_role: Optional[str] = None


@dataclass
class InviteCode:
    """프로젝트 초대 코드 해시 및 유효성 정보."""

    project_id: str
    code_digest: str
    expires_at: datetime
    revoked_at: Optional[datetime] = None

    def is_usable(self, now: datetime) -> bool:
        """초대 코드가 폐기되지 않고 유효기간 내인지 반환한다."""
        if self.revoked_at is not None:
            return False
        return self.expires_at > now


@dataclass
class Task:
    """프로젝트 업무 엔티티 (논리 삭제 지원)."""

    task_id: str
    project_id: str
    creator_id: str
    title: str
    description: str
    assignee_id: Optional[str]
    due_date: Optional[date]
    status: TaskStatus = TaskStatus.WAITING
    source_message_id: Optional[str] = None
    deleted_at: Optional[datetime] = None

    def mark_deleted(self, deleted_at: datetime) -> None:
        """업무에 삭제 시각을 기록해 논리 삭제 상태로 전환한다."""
        self.deleted_at = deleted_at

    @property
    def is_deleted(self) -> bool:
        """삭제 여부를 반환한다."""
        return self.deleted_at is not None


@dataclass
class ResultArtifact:
    """업무 결과물 링크 또는 첨부 파일 메타데이터."""

    artifact_id: str
    task_id: str
    artifact_type: str
    location_ref: str
    size_bytes: int = 0


@dataclass
class ActivityEntry:
    """프로젝트 주요 변경 활동 이력."""

    actor_id: str
    project_id: str
    subject_id: str
    subject_title: str
    action: str
    occurred_at: datetime
