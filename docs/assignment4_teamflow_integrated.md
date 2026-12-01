# Software Engineering 과제 1~4 통합 문서 - TeamFlow 설계, 구현 및 테스트

**학번·이름: 22212025 이진녕 | 대상 시스템: TeamFlow | 수정일: 2026-12-01 | 문서 상태: 과제 1~4 통합본 (구현·단위검증 완료)**

과제 1에서 정의한 대상과 범위를 과제 2의 요구사항으로 구체화하고, 과제 3에서 수립한 아키텍처와 상세 설계(`U-01~U-05`)를 과제 4에서 Python 코드로 구현한 뒤 요구사항·설계·구현 대상별 테스트 케이스로 검증한 최종 통합 문서이다.

---

## 1. 과제 1 - 프로젝트 관리

### 1.1. 대상 제어기와 목표

대상 제어기는 대학생 등 소규모 팀의 단기 프로젝트를 관리하는 웹서비스 **TeamFlow 전체 시스템**이다. 대화에서 결정한 업무, 담당자, 마감일, 결과물이 여러 도구에 흩어져 진행 상황을 확인하기 어려운 문제를 해결한다.

프로젝트를 생성하면 업무 보드·일정·채팅·공용 링크 공간을 바로 제공한다. 사용자는 한 소셜 계정으로 여러 프로젝트에 참여하며, 대화에서 만든 업무에 담당자·마감일·결과물을 연결해 진행 상황을 확인한다. 문서 작성과 개발 등 실제 작업은 외부 도구에서 수행한다.

### 1.2. 포함 범위와 WBS

| 과제 1 출처 / WBS | 기능군 | 범위 |
|---|---|---|
| SRC-01 / 3.1 | 사용자·참여 | 소셜 로그인, 초대 코드 발급·참여, 프로젝트별 역할과 권한 |
| SRC-02 / 3.2 | 프로젝트·팀 | 프로젝트 생성·정보 변경·종료일 설정, 소속 프로젝트와 팀원 조회 |
| SRC-03 / 3.3 | 업무 | 업무 생성·편집·조회·상태 갱신, 메시지를 업무로 전환 |
| SRC-04 / 3.4 | 일정·회의 | 일정 등록·조회, 가능 시간 제출, 공통 시간 계산, 회의 확정 |
| SRC-05 / 3.5 | 커뮤니케이션 | 실시간 텍스트 채팅, 기록 조회, 책갈피 저장·분류 |
| SRC-06 / 3.6 | 작업공간·결과물 | 공용·업무별 URL, 결과물 링크, 소용량 파일 등록·다운로드 |
| SRC-07 / 3.7 | 활동·진행 현황 | 활동 기록, 프로젝트·팀원별 업무 집계 |

자체 아이디·비밀번호 가입·복구, 소셜 계정 통합, 문서 공동 편집, 범용 파일 저장소·형상 관리, 음성·화상회의, 외부 작업 도구의 API 연동·동기화, 공식 과제 제출·채점은 제외한다. 소셜 로그인은 구글·네이버 중 한 제공자만 연동하며, 구현 시 선정한다.

### 1.3. 시스템 경계와 이해관계자

| 주체 | TeamFlow와 주고받는 정보 또는 책임 |
|---|---|
| 사용자 | 소셜 인증을 시작하고 프로젝트를 생성하거나 초대 코드로 참여한다. 소속 목록과 요청 결과를 확인한다. |
| 프로젝트 팀장 | 프로젝트 정보·초대 코드·팀원의 업무 역할·회의 확정을 관리한다. 소속 프로젝트의 업무를 삭제할 수 있다. |
| 프로젝트 팀원 | 소속 프로젝트에서 업무·대화·일정·결과물을 관리한다. 본인이 생성한 업무를 삭제할 수 있다. |
| 소셜 로그인 제공자 | 인증 결과와 계정 식별 정보를 제공한다. 프로젝트 소속과 권한은 TeamFlow에서 판단한다. |
| 외부 작업 도구 운영 주체 | 외부 문서와 파일의 공유 권한을 관리한다. 사용자가 등록한 URL을 통해 도구로 이동하며, TeamFlow는 외부 문서 내용을 자동으로 가져오지 않는다. |

### 1.4. 제약, 규모 및 작업 순서

개발자 1인이 분석·설계·구현·검증을 수행한다. 인증 연동 실패, 권한 오류, 채팅·파일 처리 지연에 대응하여 인증과 접근 통제를 먼저 검증하고, 이후 선택한 모듈을 통합한다.

과제 1의 잠정 규모는 **208.3 FP**이다. 데이터 75.0 FP(ILF 10, EIF 0)와 처리 133.3 FP(EI 20, EO 2, EQ 11)를 합산한 값이다. 과제 2에서 추가한 **업무 삭제(FR-31)** 는 이 값에 포함되지 않으며, 규모를 다시 산정할 때 검토한다.

작업은 **1 기획·분석 → 2 요구사항·설계 → 3 모듈 개발(과제 4 구현) → 4 통합·검증(과제 4 테스트)** 순으로 수행하며, **5 문서·관리**는 전 단계에 병행한다.

---

## 2. 과제 2 - 요구사항과 설계 추적

### 2.1. 요구사항의 정의와 적용 범위

요구사항은 사용자 목표를 달성하기 위해 시스템이 제공해야 할 기능과 충족해야 할 품질·제약이다. 기능적 요구사항(FR)은 시스템이 **무엇을 수행하는지**, 비기능적 요구사항(NFR)은 **어떤 품질과 조건을 만족하는지** 명시한다. 과제 1의 7개 기능군을 분석하여 기능 31개와 비기능 12개, 총 43개를 정의하였다.

### 2.2. 기능적 요구사항 및 설계 모듈

| 모듈 | 대응 요구사항과 동작 | 상세 설계·구현 대상 |
|---|---|---|
| M-01 인증·계정 | FR-01 소셜 로그인, FR-02 최초 내부 계정 등록 및 중복 방지, FR-03 현재 세션 종료 | U-01: FR-01·FR-02 |
| M-02 프로젝트·참여 | FR-04 프로젝트 생성 및 생성자의 팀장 등록, FR-05 정보 수정, FR-06 소속 조회, FR-07 코드 발급·재발급, FR-08 코드로 참여, FR-09 업무 역할 설정 | U-02: FR-04, U-03: FR-08 |
| M-03 업무 | FR-10 업무 생성, FR-11 편집, FR-12 상태·완료 내용 갱신, FR-13 목록·상세 조회, FR-14 메시지 전환, FR-31 권한 있는 업무 삭제 | U-04: FR-10, U-05: FR-31 |
| M-04 일정·회의 | FR-15 주요 일정 등록·조회, FR-16 회의 조율 개설, FR-17 가능 시간 제출·갱신, FR-18 공통 시간 계산, FR-19 회의 확정 | 상위 설계 범위 |
| M-05 대화 | FR-20 실시간 텍스트 송수신, FR-21 기록 조회·재접속, FR-22 개인 책갈피 저장·분류·조회 | 상위 설계 범위 |
| M-06 작업공간·결과물 | FR-23 공용·업무별 작업 URL, FR-24 결과물 URL 등록, FR-25 파일 업로드, FR-26 다운로드, FR-27 결과물 목록 | U-05 접근 차단 규칙과 연계 구현 |
| M-07 활동·집계 | FR-28 주요 변경 기록, FR-29 활동 조회, FR-30 프로젝트·개인별 완료율 집계 | U-04·U-05 기록·집계 규칙과 연계 구현 |

### 2.3. 비기능적 요구사항의 설계 반영

| ID | 품질·제약 | 설계 반영 및 확인 기준 |
|---|---|---|
| NFR-01 | 접근 통제 | 서버가 소속과 필요한 권한을 확인한다. 다른 프로젝트 ID를 직접 요청해도 조회·수정·다운로드를 거부한다. |
| NFR-02 | 인증 보안 | 인증 요청과 응답의 연계, 발급 대상, 유효기간을 검증한다. HTTPS와 보호된 세션 쿠키(Secure·HttpOnly)를 사용한다. |
| NFR-03 | 입력 안전성 | 문자열을 실행하지 않고 텍스트로 표시한다. 외부 링크는 호스트가 있는 HTTP·HTTPS URL만 허용한다. |
| NFR-04 | 파일 제한 | 허용 형식과 파일당 10 MiB·프로젝트당 100 MiB 한도를 검사한다. |
| NFR-05 | 무결성 | 중복 요청(`requestId`)을 식별하고, 업무 데이터와 활동 기록이 같은 트랜잭션에서 저장되도록 한다. 실패 시 롤백한다. |
| NFR-06 | 데이터 보존 | 계정·업무·파일·삭제 상태를 영속 저장하며 삭제 업무는 계속 숨긴다. |
| NFR-07 | 조회 응답 | POL-07 조건에서 조회 응답의 95백분위수 2초 이하, 실패율 1% 이하. |
| NFR-08 | 실시간 전달 | 정상 연결 상태에서 메시지 표시 시간의 95백분위수 2초 이하와 누락 0건. |
| NFR-09 | 호환성 | Windows의 Chrome·Edge에서 1280×720 및 390×844 화면의 핵심 흐름을 확인한다. |
| NFR-10 | 오류 대응 | 실패 원인·재시도 방법을 안내하고, 결과가 확인되지 않은 요청은 성공으로 표시하지 않는다. |
| NFR-11 | 개인정보·비밀 보호 | 계정 연결에 필요한 정보만 수집한다. 인증 토큰·세션 비밀·제공자 비밀번호를 화면·응답·일반 로그에 노출하지 않는다. |
| NFR-12 | 키보드 사용성 | 주요 입력·버튼을 키보드로 조작하고 현재 초점을 확인할 수 있게 설계한다. |

### 2.4. 적용 정책 요약 (POL-01~POL-07)

- **POL-01~POL-03:** Asia/Seoul(KST) 기준 표시. 프로젝트 종료일은 계획 정보이다. 초대 코드는 12자리 ASCII 영숫자로 발급하고 7일간 유효하며 재발급 시 이전 코드를 무효화한다. 프로젝트명 1~100자, 업무 제목 1~200자, 메시지 1~2,000자 제한(앞뒤 공백 제거 후 공백 전용 입력 거부).
- **POL-04~POL-06:** 회의 대상자는 개설 시 정하며 전원 제출 후 30분 구간 교집합 계산. 파일은 PDF·DOCX·PPTX·XLSX·TXT·PNG·JPG 허용(파일당 10 MiB, 프로젝트당 100 MiB). 완료율은 삭제되지 않은 업무 기준 소수 첫째 자리 반올림, 업무 0건이면 0.0% 및 `등록된 업무 없음` 표시.
- **POL-07:** 성능 제안 시험 조건은 2 vCPU·4 GiB, 프로젝트 10개, 업무 500개·메시지 2,000개, 동시 사용자 20명.

---

## 3. 과제 3 - 아키텍처 설계 개요

아키텍처 설계는 요구사항을 만족하도록 소프트웨어의 **구성 요소, 책임, 내부·외부 관계, 협력 방식과 인터페이스**를 정의하는 상위 설계이다.

- **설계 방법 및 아키텍처 모델:** 객체지향 설계(OOD)와 **표현–업무–데이터의 3계층 구조**(단일 애플리케이션 클라이언트–서버 배치)를 적용한다.
- **응집도와 결합도:** M-01(인증·계정), M-02(프로젝트·참여), M-03(업무) 간에 내부 객체를 직접 변경하지 않고 식별자와 서비스 인터페이스로 협력한다.

```mermaid
flowchart LR
    U["사용자 · 웹 브라우저"]
    S["외부 소셜 로그인 제공자"]
    W["외부 작업 도구"]
    subgraph TF["TeamFlow 서버 · 단일 애플리케이션"]
        P["표현 계층: 화면 응답 · 요청 처리"]
        B["업무 계층: M-01~M-07 · 권한 · 유스케이스"]
        D["데이터 계층: 저장 인터페이스 · 트랜잭션"]
        P -->|"유효한 입력과 세션 문맥"| B
        B -->|"데이터 조회와 저장"| D
    end
    DB[("관계형 데이터 저장소")]
    FS[("비공개 파일 저장소")]
    U <-->|"HTTPS · 프로젝트 채팅 연결"| P
    U <-->|"인증 화면과 콜백 이동"| S
    B <-->|"인증 응답 확인 · 계정 식별"| S
    U -->|"등록된 링크 열기"| W
    D --> DB
    D --> FS
```

---

## 4. 구조 모델: 주요 클래스와 데이터

객체를 식별자와 상태를 갖는 클래스로 정의한다.

```mermaid
classDiagram
    class Account {
        accountId
        provider
        subject
        displayName
    }
    class Session {
        sessionIdHash
        accountId
        expiresAt
        isActive(now)
    }
    class Project {
        projectId
        name
        endDate
    }
    class Membership {
        projectId
        accountId
        role
        workRole
    }
    class InviteCode {
        projectId
        codeDigest
        expiresAt
        revokedAt
        isUsable(now)
    }
    class Task {
        taskId
        projectId
        creatorId
        assigneeId
        title
        description
        dueDate
        status
        sourceMessageId
        deletedAt
        markDeleted(at)
    }
    class ResultArtifact {
        artifactId
        taskId
        type
        locationRef
        sizeBytes
    }
    class ActivityEntry {
        actorId
        projectId
        subjectId
        subjectTitle
        action
        occurredAt
    }
    Account "1" -- "0..*" Session : 로그인 세션
    Account "1" -- "0..*" Membership : 참여자
    Project "1" -- "1..*" Membership : 프로젝트 소속
    Project "1" -- "0..*" InviteCode : 초대 코드 이력
    Project "1" -- "0..*" Task : 업무
    Account "1" -- "0..*" Task : 생성
    Task "0..*" --> "0..1" Account : 담당
    Task "1" -- "0..*" ResultArtifact : 결과물
    Project "1" -- "0..*" ActivityEntry : 활동
```

- `Account(provider, subject)` 유일 유지, `Session`은 해시 키와 만료·폐기 상태 관리.
- `Membership(projectId, accountId)` 유일 유지 (`LEADER` / `MEMBER`).
- `InviteCode`는 원문 대신 SHA-256 해시(`code_digest`)를 저장하며 프로젝트당 현재 유효 코드 1개를 유지.
- `Task.deleted_at`이 `None`이면 활성 업무, 값이 있으면 목록·상세·집계·결과물 접근에서 제외한다.

---

## 5. 상세 설계 - 핵심 유닛 5개 (U-01~U-05)

| 유스케이스 / 유닛 | 서비스 클래스 및 대표 연산 | 핵심 규칙 및 예외 |
|---|---|---|
| UC-01 / U-01 | `SocialLoginService.complete_login(callback, login_context)` | 취소(`AUTH_CANCELLED`), 요청 문맥 일회성·만료·연계 검증(`INVALID_AUTH_RESPONSE`), `SocialAuthGateway` 검증, `Account`·`Session` 트랜잭션 저장 |
| UC-02 / U-02 | `ProjectCreationService.create_project(actor, input_data, request_id)` | 세션 검증(`UNAUTHENTICATED`), 이름 1~100자·달력 날짜(`INVALID_INPUT`), `requestId` 멱등성(`REQUEST_CONFLICT`), `Project` + `LEADER Membership` 원자적 저장 |
| UC-03 / U-03 | `InviteJoinService.join_project_by_invite(actor, code)` | 세션 검증, 12자리 영숫자·해시·만료·폐기 검증(`INVALID_INVITE`), 기존 소속 시 역할 유지, 신규 시 `MEMBER` 저장 |
| UC-04 / U-04 | `TaskCreationService.create_task(actor, project_id, input_data, request_id)` | 소속 검증(`NOT_FOUND`), 제목 1~200자·마감일·동일 프로젝트 담당자 검증(`INVALID_INPUT`), `WAITING` 상태 `Task` + `TASK_CREATED` 활동 원자적 저장 |
| UC-05 / U-05 | `TaskDeletionService.delete_task(actor, project_id, task_id, confirmed, request_id)` | 삭제 확인(`CONFIRMATION_REQUIRED`), 소속(`NOT_FOUND`), 팀장/작성자 권한(`FORBIDDEN`), `Task.mark_deleted(now)` + `TASK_DELETED` 활동 저장, 재삭제 시 중복 활동 방지 |

---

## 6. 설계 산출물 일관성 점검

기능 모델(`UC-01~UC-05`), 구조 모델(도메인 엔티티), 행위 모델(각 서비스 시퀀스)이 1:1로 대응되도록 설계하였으며, 과제 4에서는 이 5개 유닛 전부를 Python 코드로 구현하고 단위·설계·요구사항 테스트로 검증한다.

---

## 7. 과제 4 - 구현 (Implementation)

### 7.1. 코딩 표준 및 설계 원칙 (강의자료 06강 적용)

강의자료 `[SE] 06_Implementation.pdf`의 가독성·단순성·모듈화·표준 준수 원칙에 따라 아래 기준을 적용하고 정적 계측으로 준수 여부를 확인했다.

| 코딩 규칙 | 적용 기준 | 실제 구현 측정 결과 (`backend/teamflow/*.py`) |
|---|---|---|
| 파일 크기 제한 | 소스 파일당 200줄 이내 | 전체 11개 파일 모두 19~200줄 범위 준수 (최대 `storage.py` 200줄) |
| 함수 크기 제한 | 함수/메서드당 70줄 이내 | 전체 함수 최대 61줄 (`task_creation.py: create_task`) |
| 줄 길이 제한 | 한 줄 80자 이내 | 전체 파일 최대 줄 길이 77자 |
| 헤더·문서 주석 | 작성자·작성일·목적·개정이력 및 Docstring | 모든 모듈 상단 헤더 주석 및 클래스/메서드 Docstring 작성 |
| 비밀정보 분리 | URL·시크릿·토큰 하드코딩 금지 | 외부 인증 게이트웨이 인터페이스(`SocialAuthGateway`) 분리, 세션·초대 코드는 SHA-256 해시 저장 |
| KISS 및 SRP | 단순하고 단일 책임을 갖는 구조 | 인증/프로젝트/초대/업무생성/업무삭제/공통검증/저장소 계층 분리 |

### 7.2. 구현 모듈 및 디렉터리 구조

구현 코드는 `backend/teamflow/` 패키지에 배치하였다.

| 파일 경로 | 계층 / 역할 | 대응 설계 요소 | 줄 수 |
|---|---|---|---:|
| [errors.py](../backend/teamflow/errors.py) | 공통 예외 (`TeamFlowError`) | 서비스 예외 코드 표준화 | 19 |
| [models.py](../backend/teamflow/models.py) | 도메인 모델 (`Account`, `Session`, `Project`, `Membership`, `InviteCode`, `Task`, `ResultArtifact`, `ActivityEntry`) | 4절 클래스 다이어그램 | 173 |
| [validators.py](../backend/teamflow/validators.py) | 입력 정규화·달력 검증·초대 형식·해시·완료율 계산 | `POL-01~POL-03`, `POL-06` | 98 |
| [storage.py](../backend/teamflow/storage.py) | 데이터 계층 (`InMemoryRepository`), 스냅샷 기반 트랜잭션 롤백·락·유일성·멱등성 레코드 | 3절 데이터 계층, `NFR-05` | 200 |
| [common.py](../backend/teamflow/common.py) | 세션 인증 검사 및 `requestId` 멱등성 조회/저장 헬퍼 | `NFR-01`, `NFR-02`, `NFR-05` | 72 |
| [social_login.py](../backend/teamflow/social_login.py) | **U-01**: `SocialAuthGateway`, `SocialLoginService` | `UC-01`, `FR-01~02`, `NFR-02·11` | 119 |
| [project_creation.py](../backend/teamflow/project_creation.py) | **U-02**: `ProjectCreationService` | `UC-02`, `FR-04`, `POL-01·03` | 92 |
| [invite_join.py](../backend/teamflow/invite_join.py) | **U-03**: `InviteJoinService` | `UC-03`, `FR-08`, `POL-02` | 73 |
| [task_creation.py](../backend/teamflow/task_creation.py) | **U-04**: `TaskCreationService` | `UC-04`, `FR-10`, `FR-28` | 167 |
| [task_deletion.py](../backend/teamflow/task_deletion.py) | **U-05**: `TaskDeletionService` 및 연계 `TaskQueryService` | `UC-05`, `FR-31`, `FR-13·26~30` | 181 |
| [__init__.py](../backend/teamflow/__init__.py) | 패키지 공개 심볼 내보내기 | 전체 패키지 API | 57 |

### 7.3. 유닛별 핵심 구현 결과

1. **U-01 소셜 로그인 (`SocialLoginService`)**
   - `complete_login()`은 취소 응답 시 `AUTH_CANCELLED`를 즉시 반환하고, `_consume_login_context()`로 `state_token`, `browser_binding`, 만료 시각, 일회성 사용 여부를 검사한 뒤 `used = True`로 소비한다.
   - `SocialAuthGateway` 추상 클래스로 외부 제공자 의존성을 격리했으며, `Secure`·`HttpOnly` 속성이 설정된 세션 쿠키 메타를 반환하고 외부 제공자 토큰은 응답에 노출하지 않는다.
2. **U-02 프로젝트 생성 (`ProjectCreationService`)**
   - `create_project()`는 세션 검증과 입력(이름 1~100자, 달력상 유효 날짜) 검증 후 `repo.transaction()` 내부에서 `Project`와 `Role.LEADER` `Membership`을 함께 저장한다. 예외 발생 시 스냅샷 롤백으로 프로젝트만 남는 상태를 방지한다.
3. **U-03 초대 코드 참여 (`InviteJoinService`)**
   - `join_project_by_invite()`는 12자리 영숫자 형식(`^[A-Za-z0-9]{12}$`)과 SHA-256 해시로 후보 초대를 찾은 뒤 트랜잭션 락 안에서 현재 프로젝트 초대 일치·폐기·만료를 재검증한다. 이미 소속된 사용자는 기존 역할(`LEADER` 등)을 유지하고 신규 참여자만 `MEMBER`로 등록한다.
4. **U-04 업무 생성 (`TaskCreationService`)**
   - `create_task()`는 소속 확인(미소속 시 `NOT_FOUND`), 제목 1~200자, 선택적 마감일, 동일 프로젝트 소속 담당자 검증을 수행한 뒤 `TaskStatus.WAITING` 상태의 `Task`와 `TASK_CREATED` `ActivityEntry`를 같은 트랜잭션에 저장한다.
5. **U-05 업무 삭제 및 조회 연계 (`TaskDeletionService`, `TaskQueryService`)**
   - `delete_task()`는 `confirmed is True` 검증 후 소속·업무 존재·권한(`Role.LEADER` 또는 `creator_id == actor.account_id`)을 확인한다. `task.mark_deleted(now)`로 논리 삭제하고 `TASK_DELETED` 활동에 업무 제목(`subject_title`)을 보존하며, 이미 삭제된 업무는 추가 활동을 기록하지 않는다.
   - 연계된 `TaskQueryService`는 삭제된 업무의 상세 조회·결과물 조회를 `NOT_FOUND`로 차단하고, `calculate_completion_rate()`를 통해 활성 업무 기준 완료율(0건 시 `0.0%`·`등록된 업무 없음`)을 산출한다.

---

## 8. 과제 4 - 소프트웨어 테스트 (Software Testing)

### 8.1. 테스트 전략 및 기법 (강의자료 07강 적용)

- **V&V 관점:** 본 단계의 자동화 테스트는 명세된 요구사항·설계·구현 기준 충족 여부를 확인하는 **동적 Verification(동적 테스트)** 에 해당한다.
- **테스트 레벨:** 단위 테스트(Unit Testing: `U-01~U-05` 내부 분기 및 검증기)와 모듈 통합 테스트(Integration Testing: 서비스–저장소 트랜잭션·멱등성·권한·집계 연계)를 수행한다.
- **기법 적용:**
  - **요구사항 대상 (Black-Box):** 동등 분할(Equivalence Partitioning), 경계값 분석(Boundary-Value Analysis), 오류 추정(Error Guessing)
  - **설계 대상 (Design-Based):** 모듈 인터페이스 계약, 시퀀스 흐름, 트랜잭션 롤백(장애 주입), 멱등성 충돌, 상태 전이
  - **구현 대상 (White-Box):** 문장 커버리지(Statement), 분기 커버리지(Branch/Decision), 조건/다중 조건 커버리지(Condition / Multiple Condition Coverage)

### 8.2. 대상 1: 요구사항 테스트 케이스 (7건, [test_requirements.py](../backend/tests/test_requirements.py))

| TC ID | 관련 요구사항 / 기법 | 사전 조건 | 입력값 | 예상 출력값 | 실제 결과 | 판정 |
|---|---|---|---|---|---|---|
| `TC-REQ-01` | `FR-01`, `FR-02` / 동등 분할 | 게이트웨이에 `"sub-1"` 계정 토큰 등록 | (1) `cancelled=True` 콜백<br>(2) 동일 `("google","sub-1")` 서로 다른 `display_name`으로 2회 로그인 | (1) `AUTH_CANCELLED`<br>(2) 동일 `account_id` 반환, 내부 계정 1건 유지 | 동일 `account_id` 및 계정 1건 확인 | **PASS** |
| `TC-REQ-02` | `FR-04`, `POL-03` / 경계값 분석(BVA) | 로그인된 사용자 세션 | `name`: `""`, `"   "`, `"A"`(1자), `"X"*100`(100자), `"X"*101`(101자), `end_date="2026-02-30"` | 1자·100자만 `LEADER`로 생성 성공; 공백·0자·101자·잘못된 날짜는 `INVALID_INPUT` | 6개 파라미터 케이스 전부 일치 | **PASS** |
| `TC-REQ-03` | `FR-08`, `POL-02` / BVA·오류 추정 | 프로젝트 생성 및 구 코드→신 코드 재발급 상태 | `"SHORT123"`, `"TOO_LONG_1234"`, `"AB12CD34EF!@"`, 구 코드, 유효 신 코드, 7일+1초 경과 후 신 코드 | 형식 오류·구 코드·만료 코드는 `INVALID_INVITE`; 유효 신 코드는 `MEMBER` 참여 | 모든 분기 기대와 일치 | **PASS** |
| `TC-REQ-04` | `FR-10`, `POL-03` / BVA·동등 분할 | 프로젝트 P1 소속 `u1`, 미소속 `u2` | `title`: `"A"`(1자), `"T"*200`(200자), `"   "`, `"T"*201`(201자), `assignee_id=u2` | 1자·200자 `WAITING` 생성; 공백·201자·타 프로젝트 담당자는 `INVALID_INPUT` | 모두 기대와 일치 | **PASS** |
| `TC-REQ-05` | `FR-31`, `NFR-01` / 권한·오류 추정 | 팀장, 작성자(`m1`), 일반 팀원(`m2`), 외부인(`o1`) | `confirmed=False`, `m2` 삭제 요청, `o1` 삭제 요청, 팀장 삭제 요청 | 각각 `CONFIRMATION_REQUIRED`, `FORBIDDEN`, `NOT_FOUND`, `deleted=True` | 4개 권한·확인 결과 일치 | **PASS** |
| `TC-REQ-06` | `FR-26~30`, `POL-06` / 시나리오 계산 | 업무 4건 중 완료 1건(`T0`, 결과물 첨부) → 완료율 25.0% | 완료 업무 `T0` 삭제 후 완료율·결과물·활동 조회 | 완료율 `0.0%`, 결과물 조회 `NOT_FOUND`, 활동 최신 항목 `TASK_DELETED`(`"T0"`) | `0.0%`·차단·활동 기록 일치 | **PASS** |
| `TC-REQ-07` | `NFR-02`, `NFR-11` / 보안 점검 | 네이버 콜백 토큰 `"secret-provider-tok"` | 정상 `complete_login` 호출 응답 검사 | `cookie.secure=True`, `httponly=True`, 응답 내 외부 토큰 문자열 미포함 | 쿠키 속성·비밀 미노출 확인 | **PASS** |

### 8.3. 대상 2: 설계 테스트 케이스 (6건, [test_design.py](../backend/tests/test_design.py))

| TC ID | 관련 설계 / 검증 관점 | 사전 조건 | 입력 / 장애 주입 | 예상 출력 및 상태 | 실제 결과 | 판정 |
|---|---|---|---|---|---|---|
| `TC-DES-01` | `U-01` 시퀀스 / 인터페이스·일회성 | `StubAuthGateway` 오류 설정 | (1) 게이트웨이 `AUTH_PROVIDER_UNAVAILABLE` 발생<br>(2) 동일 `loginContext` 재사용 | (1) `Account`·`Session` 0건<br>(2) 재사용 시 `INVALID_AUTH_RESPONSE` | 계정·세션 0건 및 재사용 차단 | **PASS** |
| `TC-DES-02` | `U-02` 트랜잭션 / 원자성 롤백 | 로그인 사용자, `save_membership` 예외 주입 | `create_project` 호출 | `RuntimeError` 전파 및 `projects`·`memberships` 모두 0건 롤백 | 프로젝트 단독 잔존 0건 | **PASS** |
| `TC-DES-03` | `U-03` 상태 / 역할 보존 | 프로젝트 생성자(`LEADER`), 유효 초대 코드 | 팀장이 자신의 프로젝트 초대 코드 입력 | `role="LEADER"`, `joined_new=False` (강등 방지) | `LEADER` 유지 확인 | **PASS** |
| `TC-DES-04` | `U-02` `requestId` / 멱등성·충돌 | 로그인 사용자 | 동일 `"idem-1"`로 동일 입력 2회 후 다른 `name` 1회 요청 | 2회차 동일 `project_id` 재사용(프로젝트 1건); 3회차 `REQUEST_CONFLICT` | 재사용·충돌 판정 일치 | **PASS** |
| `TC-DES-05` | `U-04` 트랜잭션 / 원자성 롤백 | 프로젝트 소속 사용자, `append_activity` 예외 주입 | `create_task` 호출 | `RuntimeError` 전파 및 `tasks`·`activities` 모두 0건 롤백 | 부분 저장 없이 전체 롤백 | **PASS** |
| `TC-DES-06` | `U-05` 상태 전이 / 중복 활동 방지 | 이미 삭제된 업무 `task_id` | 새 `request_id="d-2"`로 `delete_task` 재호출 | `deleted=True` 반환하되 `TASK_DELETED` 활동 추가 미기록 | 활동 건수 변동 없음 확인 | **PASS** |

### 8.4. 대상 3: 구현 테스트 케이스 (6건, [test_implementation.py](../backend/tests/test_implementation.py))

| TC ID | 대상 모듈 / 화이트박스 기법 | 테스트 조건 및 커버 경로 | 입력값 | 예상 출력값 | 실제 결과 | 판정 |
|---|---|---|---|---|---|---|
| `TC-IMP-01` | `social_login.py` / 분기·조건 커버리지 | `error=="access_denied"`, `used=True`, `expires_at==now`, `state_token`·`browser_binding` 불일치 | 5개 실패 분기 조합 입력 | 각각 `AUTH_CANCELLED` 및 `INVALID_AUTH_RESPONSE` | 5개 분기 모두 통과 | **PASS** |
| `TC-IMP-02` | `common.py` / 분기 커버리지 | `actor=None`, `account_id` 불일치, `session.revoked=True` | 각 비정상 `Actor`/세션 상태 | 모두 `UNAUTHENTICATED` 예외 | 3개 인증 실패 분기 확인 | **PASS** |
| `TC-IMP-03` | `validators.py` / 문장·분기 커버리지 | 비문자열 제목, `datetime` 객체 날짜, 정수형 날짜, `date` 직통, 비문자열 코드, 빈 업무 완료율 | 경계·비정상 타입 입력 및 `[]` | 타입 오류 `INVALID_INPUT`, `is_valid_invite_format(int)==False`, `0.0%`·`"등록된 업무 없음"` | 모든 분기 통과 | **PASS** |
| `TC-IMP-04` | `invite_join.py` / 다중 조건 커버리지 | 미등록 다이제스트, `revoked_at != None` 폐기 코드 조건 | `"UNKN12345678"`, 폐기된 `"REVK12345678"` | 모두 `INVALID_INVITE` 예외 | 미등록·폐기 조건 확인 | **PASS** |
| `TC-IMP-05` | `task_creation.py` / 분기 커버리지 | 미소속 프로젝트, `description=123`, `assignee_id=123`, 공백 `request_id`, `description=None, due_date=""` | 비정상 타입 및 생략 선택값 | 각각 `NOT_FOUND`/`INVALID_INPUT`, 선택값 생략 시 `WAITING` 생성 | 5개 분기 모두 통과 | **PASS** |
| `TC-IMP-06` | `task_deletion.py` / 다중 조건(MCC)·분기 | `(is_leader, is_creator)` 4가지 조합 `(T,T)`, `(T,F)`, `(F,T)`, `(F,F)`, 미존재 업무, 조회 차단 분기 | 각 역할별 삭제 요청 및 `TaskQueryService` 호출 | `(F,F)`만 `FORBIDDEN`, 미존재·삭제업무·외부인 조회는 `NOT_FOUND` | 4조합 및 조회 분기 통과 | **PASS** |

### 8.5. 테스트 실행 결과 및 커버리지 요약

`python -m pytest backend/tests -v` 실행 결과, 파라미터화 케이스 6건을 포함한 **총 24개 테스트 케이스가 전원 통과(24 passed, 0 failed)** 하였다. 또한 Python 표준 라이브러리 `trace` 기반 문장 실행 계측에서 `backend/teamflow/` 11개 모듈 전체에 걸쳐 총 **714개 실행 문장 라인**이 테스트 스위트에 의해 실행됨을 확인하였다.

---

## 9. 과제 1~4 종합 추적성 매트릭스

| 과제 1 (SRC) | 과제 2 (FR / NFR / POL) | 과제 3 (모듈 / 유닛 / 클래스) | 과제 4 구현 파일 | 과제 4 테스트 케이스 |
|---|---|---|---|---|
| SRC-01 | FR-01, FR-02, NFR-02, NFR-11 | M-01 / U-01 / `SocialLoginService`, `SocialAuthGateway`, `Account`, `Session` | [social_login.py](../backend/teamflow/social_login.py), [models.py](../backend/teamflow/models.py) | `TC-REQ-01`, `TC-REQ-07`, `TC-DES-01`, `TC-IMP-01`, `TC-IMP-02` |
| SRC-02 | FR-04, NFR-01, NFR-05, POL-01·03 | M-02 / U-02 / `ProjectCreationService`, `Project`, `Membership` | [project_creation.py](../backend/teamflow/project_creation.py), [storage.py](../backend/teamflow/storage.py) | `TC-REQ-02`, `TC-DES-02`, `TC-DES-04`, `TC-IMP-02`, `TC-IMP-03` |
| SRC-01 | FR-08, NFR-01, NFR-05, POL-02 | M-02 / U-03 / `InviteJoinService`, `InviteCode`, `Membership` | [invite_join.py](../backend/teamflow/invite_join.py), [validators.py](../backend/teamflow/validators.py) | `TC-REQ-03`, `TC-DES-03`, `TC-IMP-03`, `TC-IMP-04` |
| SRC-03, SRC-07 | FR-10, FR-28, NFR-01, NFR-05, POL-03 | M-03·M-07 / U-04 / `TaskCreationService`, `Task`, `ActivityEntry` | [task_creation.py](../backend/teamflow/task_creation.py), [common.py](../backend/teamflow/common.py) | `TC-REQ-04`, `TC-DES-04`, `TC-DES-05`, `TC-IMP-05` |
| SRC-03, SRC-06, SRC-07 | FR-31, FR-13, FR-26~30, NFR-01·05·06, POL-06 | M-03·M-06·M-07 / U-05 / `TaskDeletionService`, `TaskQueryService`, `ResultArtifact` | [task_deletion.py](../backend/teamflow/task_deletion.py), [storage.py](../backend/teamflow/storage.py) | `TC-REQ-05`, `TC-REQ-06`, `TC-DES-06`, `TC-IMP-06` |
