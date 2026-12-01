"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : TeamFlow 입력 검증, 정책(POL-01~06) 계산 및 해시 유틸리티
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""

from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import re
from typing import Any, Iterable, Optional

from .errors import TeamFlowError
from .models import Task, TaskStatus

KST = timezone(timedelta(hours=9))
INVITE_PATTERN = re.compile(r"^[A-Za-z0-9]{12}$")


def current_kst() -> datetime:
    """Asia/Seoul(POL-01) 기준 현재 시각을 반환한다."""
    return datetime.now(KST)


def normalize_required_text(
    raw_value: Any,
    min_len: int,
    max_len: int,
    field_name: str,
) -> str:
    """앞뒤 공백 제거 후 공백 전용 및 길이 범위를 검증한다(POL-03)."""
    if not isinstance(raw_value, str):
        raise TeamFlowError("INVALID_INPUT", f"{field_name} must be str.")
    trimmed = raw_value.strip()
    length = len(trimmed)
    if length < min_len or length > max_len:
        raise TeamFlowError(
            "INVALID_INPUT",
            f"{field_name} length must be {min_len}..{max_len}.",
        )
    return trimmed


def parse_calendar_date(raw_value: Any, field_name: str) -> date:
    """문자열(YYYY-MM-DD) 또는 date 객체의 달력 유효성을 검사한다."""
    if isinstance(raw_value, datetime):
        raise TeamFlowError("INVALID_INPUT", f"{field_name} must be date.")
    if isinstance(raw_value, date):
        return raw_value
    if not isinstance(raw_value, str):
        raise TeamFlowError("INVALID_INPUT", f"{field_name} is invalid.")
    try:
        return date.fromisoformat(raw_value.strip())
    except ValueError as exc:
        raise TeamFlowError(
            "INVALID_INPUT", f"{field_name} is not a valid date."
        ) from exc


def is_valid_invite_format(code: Any) -> bool:
    """12자리 ASCII 영숫자 초대 코드 형식을 검사한다(POL-02)."""
    if not isinstance(code, str):
        return False
    return bool(INVITE_PATTERN.fullmatch(code))


def hash_secret(raw_value: str) -> str:
    """원문을 직접 저장하지 않도록 SHA-256 다이제스트를 생성한다."""
    return hashlib.sha256(raw_value.encode("utf-8")).hexdigest()


def hash_request_payload(payload: dict[str, Any]) -> str:
    """멱등성 비교를 위해 요청 입력을 정규화된 해시로 변환한다."""
    encoded = json.dumps(payload, sort_keys=True, default=str)
    return hash_secret(encoded)


def calculate_completion_rate(tasks: Iterable[Task]) -> dict[str, Any]:
    """활성 업무 기준 전체 수, 완료 수, 완료율을 계산한다(POL-06)."""
    active = [task for task in tasks if not task.is_deleted]
    total_count = len(active)
    if total_count == 0:
        return {
            "total": 0,
            "completed": 0,
            "rate": 0.0,
            "empty_label": "등록된 업무 없음",
        }
    completed = sum(1 for task in active if task.status == TaskStatus.DONE)
    rate = round((completed / total_count) * 100.0, 1)
    return {
        "total": total_count,
        "completed": completed,
        "rate": rate,
        "empty_label": None,
    }
