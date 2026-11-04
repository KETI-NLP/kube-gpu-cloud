# 원래 사고 실행의 영구 재실행 거절

2026-11-04 · 기반 `9c5b9882` · v0.829 후속 / schema067 유지.

원문 유실 사고가 접수된 원래 group과 attempt는 이후 노드를 다시 사용할 수 있게 되더라도
새 실행을 거절해야 한다. 기존 불변 사고 요청을 중앙 runtime 권한 검사에 연결해 이 구분을
구현했다. 노드 전체 격리, 실제 host 종료와 장치 재수용은 각각 별도 조건이다.

후속 [중앙966 실제 공급과 원래 사고 접수](incident-recovery-deployment.md)에서 이 구현을
원래 R2 API에 공급하고 최초 요청/영구 retired/중앙 격리를 실제 확인했다. 아래 로컬 시험의
수용 수준은 그대로이며 실제 host 종료·장치 재수용·사고 회계는 아직 남아 있다.

## 원래 요청과 거절 범위

기존 `control.serving_group_events`의 최초 `LostEvidenceIncidentRequested`를 사용한다.
같은 불변 group ID와 target의 group ID·attempt ID를 대조하며, 재계획이나 후행 관측으로
이 기준을 교체하지 않는다. 메모리 flag, timeout, 별도 호스트 저장소나 새 migration은 없다.
사고 접수와 감사의 원자 commit으로 거절이 시작되고 감사 실패 시 함께 rollback된다.

현재 runtime 검사는 기존 관리자·프로젝트 권한과 tenant/Credit/deployment/group/workload
잠금을 획득한 뒤 원래 attempt의 거절을 먼저 확인한다. 이어 다른 사고와 겹치는 노드의
기존 격리도 확인한다. 두 판단은 서로를 대체하지 않는다.

- 원래 사고 attempt는 노드 격리 판단이 허용으로 바뀌어도 새 실행을 거절한다.
- 다른 attempt는 원래 실행의 거절 대상이 아니지만 현재 노드 격리에는 계속 종속된다.
- 다른 group·attempt·binding을 요청에 넣어도 기존 원래 binding 검사를 통과해야 한다.

`create`, `start`, `device-allow`, 새 deadline anchor·timer와 helper 조회를 거절한다.
호출자가 `Owned` phase를 선택해도 우회하지 못한다. 기존 오류 코드
`ServingIncidentQuarantined`를 유지하고, 원래 사고 실행의 거절임을 메시지로 구분한다.
program·member·sandbox 사전 준비와 member resolution도 같은 검사에 연결된다.

`state`, `terminate`, `kill`, `delete`, `device-deny`, deadline stop 경로는 유지한다.
이때도 현재 관리자·프로젝트 권한, 원래 binding과 host 자원 소유권 검사는 생략하지 않는다.
tenant 관리자 사고 조회와 native 정리 권한은 기존 계약대로 구분한다. 프로젝트 membership을
잃어도 유효한 tenant 관리자는 사고 자료를 조회할 수 있지만 native 정리 권한을 얻지는 않는다.

## 조회와 호환성

기존 사고 GET에 `execution_retirement`를 추가한다. 공식 client·CLI는 같은 결과를 전달한다.
profile은 `incident-execution-retirement/v1`이며 다음 값을 포함한다.

| 값 | 의미 |
| --- | --- |
| group_id와 attempt_id | 원래 실행 범위 |
| retired | 이 실행에 불변 사고 요청이 존재하는지 |
| incident_id와 incident_request_sha256 | 최초 요청과 그 원문 digest, 미접수 시 null |
| native_fence_verified와 device_reaccepted | 항상 false |

이 조회는 원래 요청이나 target에 필드를 삽입하지 않는다. 기존 plan SHA, maintenance receipt,
driver의 source/서명 입력과 노드 격리 projection을 변경하지 않는다. 사고 요청 replay는
현재 실행권이 아닌 과거 receipt이며, 새 거절 해제 API도 제공하지 않는다.

## 실행 도중 사고 접수와 재시작

사고 접수와 runtime 조회는 기존 같은 group 및 tenant 잠금으로 직렬화한다. commit 대기 중인
사고 뒤에 시작한 runtime 검사는 접수 후 거절을 읽는다. 이미 DB 조회를 마친 외부 I/O를
이 잠금만으로 취소할 수 있다는 뜻은 아니다.

기존 `CentralRuntimePermissions`는 같은 원래 custody에서 native 부작용 전후에 다시 조회한다.
로컬 통합에서는 공식 API 접수를 다음 네 지점에 연결했다.

1. 첫 Create 전에는 새 Dispatch와 native 효과가 없다.
2. 내구 Dispatch 뒤·native 효과 전에는 미확정 원래 intent를 보존하고 실행하지 않는다.
3. native 효과 뒤·Receipt 전에는 효과를 되돌렸다고 꾸미지 않고 Unresolved로 보존한다.
4. 완료 Receipt 뒤에는 그 원문을 유지하고, 다시 받은 Create를 실행하지 않는다.

같은 journal을 다시 열어도 새 Create·Start·device-allow는 거절하며 원래 State·Kill·Delete는
현재 권한 아래 진행한다. State의 합성 stopped 응답이나 시험 ELF의 종료를 실제 GPU 종료로
사용하지 않는다. 실제 OS·BPF·GPU 반환 권위는 이 로컬 fixture에 없다.

## 검증과 남은 수용

[검증 기록](../evidence/incident-execution-retirement-2026-11-04.json)에 고정 관련 회귀,
전체 수집과 실제 실행 수, 예비 실패, 보존 감사를 구분한다. 새 `/tmp` PostgreSQL·실제 API
ASGI·불변 SQLite journal·자기 임시 ELF를 사용하며 실제 클러스터에는 적용하지 않았다.

다음은 이미 관측한 admission, 유지보수·source 전환·driver 입력과 원래 실행의 거절을
실제 장치 재수용으로 결합하는 것이다. 내구 key·DB/원문 복구 준비와 필요한 제품 공급을
묶고, 실제 종료·장치 접근 회수와 현재 상태를 독립적으로 확인해야 한다. 이어 독립 최종 심사와
기존 중앙 운영 부담·hold·quota·호출 slot의 원자적 사고 종결을 구현한다.

중앙 거절 자체는 host fence나 물리 반환이 아니며 예약·hold·slot을 해제하지 않는다.
공식 사고 종결 뒤 새 실제 GPU의 비영 정상 정산과 다중 노드 실행, 동일 설치 P2, P3와 고정
후보 전체 회귀가 남아 있다. 완료한 조사·관측을 반복하거나 선택 연구를 추가 출시 조건으로
만들지 않는다.
