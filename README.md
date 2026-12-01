# 소프트웨어 공학 과제 (TeamFlow)
본 프로젝트는 3-2 소프트웨어 공학 과제용 프로젝트입니다.

## 과제 문서

- [과제 2: TeamFlow 요구사항 명세](docs/assignment2_requirements.md)
- [과제 2: 요구사항 검토 보고서](docs/assignment2_requirements_review.md)
- [과제 1~3 통합 문서: TeamFlow 아키텍처 및 상세 설계](docs/assignment3_teamflow_integrated_design.md)
- [과제 1~4 통합 문서: TeamFlow 설계, 구현 및 테스트](docs/assignment4_teamflow_integrated.md)

## 과제 4 구현 및 테스트 실행 방법

Python 3.10+ 및 `pytest` 환경에서 아래 명령으로 전체 테스트(요구사항·설계·구현 대상 총 24건)를 실행할 수 있습니다.

```bash
python -m pytest backend/tests -v
```

- 구현 코드: `backend/teamflow/` (`U-01`~`U-05` 서비스, 도메인 모델, 저장소, 정책 검증기)
- 테스트 코드: `backend/tests/` (`test_requirements.py`, `test_design.py`, `test_implementation.py`)
