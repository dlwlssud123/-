"""
최초 작성자 : 22212025 이진녕
최초 작성일 : 2026-12-01
최초 변경일 : 2026-12-01
목적 : TeamFlow 서비스 공통 예외 및 오류 코드 정의
개정 이력 : 22212025 이진녕, 2026-12-01 (ver. 01)
"""


class TeamFlowError(Exception):
    """TeamFlow 업무 규칙 및 인증 예외의 기본 클래스."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def __repr__(self) -> str:
        return f"TeamFlowError(code={self.code!r}, message={self.message!r})"
