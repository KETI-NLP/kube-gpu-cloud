# 사고 노드의 중앙 사용자 추론 실행 격리

2026-11-04 · 기반 `25f62658` · v0.829 후속 / schema067 유지.
[사고 접수](lost-evidence-incident-intake.md) · [유지보수](incident-maintenance-history.md) ·
[단회 재부팅 제어](incident-reboot-control.md).

후속 [중앙966 공급과 원래 사고 접수](incident-recovery-deployment.md)에서 원래 R2의 최초
요청 1건과 현재 중앙 격리·영구 재실행 거절을 실제 적용·조회했다. GPU예약2·hold180을
유지했으며 native 종료·장치 재수용·최종 사고 회계나 노드 격리 해제는 수행하지 않았다.

후속 [원래 사고 실행의 영구 거절](incident-execution-retirement.md)은 최초 group/attempt를
중앙 runtime 검사에 별도로 결속한다. 향후 노드 격리 해제와 원래 실행의 부활 방지를 구분하며,
State·정리·현재 권한을 유지한다. 실제 host 종료/장치 재수용이나 격리 해제를 수행한 것은 아니다.

후속 [자체 CUDA context 검증](incident-driver-probe.md)은 같은 유지보수 After·현재 source에
결속한 제한된 driver 동작을 별도 내구 기록으로 보존한다. 이 기록·심사만으로 중앙 격리를
해제하거나 host fence·과거 종료·물리 반환으로 승격하지 않는다.

## 해결하는 결손

기존 Cancel·현재 권한 검사는 원래 실행의 새 admission을 거절한다. 그러나 같은 사고 노드를
다른 사용자 추론 그룹이 선택하는 것과, 호출자가 Owned phase를 골라 요청하는 실행 동작에
대한 사고 전용 거절은 별개다. 이미 가진 단일 실행 journal의 Known replay가 새 부작용을
만들지 않는다는 경계도 중앙 노드 격리를 대신하지 않는다.

별도 회계기·허가 DB·새 migration 없이 기존 불변 `LostEvidenceIncidentRequested` 사건의
고정 target을 중앙 실행 격리 근거로 재사용한다. 사고 접수와 감사가 같은 트랜잭션으로
commit되어야 격리가 생기며 감사 실패 시 함께 rollback된다. 접수 응답 유실이나 API/worker
재시작, 이후 source/plan 변경으로 원래 사건이 없어지지 않는다.

## 범위와 잠금

격리 신원은 **cluster UID + node UID**다. GPU reset/driver 유지보수·노드 재부팅의 영향이
노드 전체이므로 장치 별칭·namespace·tenant·프로젝트·source epoch를 격리 우회 키로 쓰지 않는다.
현재 지원 범위에서는 해당 노드의 사용자 추론 새 실행을 보수적으로 거절한다. 다른 cluster나
겹치지 않는 node는 차단하지 않고, 두 노드 중 하나라도 겹치면 거절한다.

사고 접수와 각 중앙 실행 검사는 같은 노드별 transaction advisory lock을 UID 정렬 순서로
획득한다. 기존 principal/Credit/deployment/group/workload/예약 잠금과 결합하며 node I/O 동안
DB 트랜잭션을 잡지 않는다. 원래 사건과 교차하는 그룹 수는 최대64까지만 요약하고, 넘으면
count_truncated를 표시해도 차단은 유지한다. 다른 tenant의 사건·그룹 ID·owner·원문은 반환하지 않는다.
현재 경쟁 수용은 기본 READ COMMITTED UoW 기준이며, 실제 공급 전 managed DB 역할/DSN의
isolation 설정도 이 지원 계약과 대조해야 한다. 과거 snapshot의 반복 조회를 최신 허용 판단으로
쓰지 않으며 다른 isolation 설정까지 이번 시험으로 수용했다고 주장하지 않는다.

이는 중앙 허용 판단의 경쟁을 직렬화하는 잠금이지 분산 실행 fence가 아니다. 이미 발행되어
외부 I/O 중인 명령을 되돌리거나 호스트의 독립 실행·다른 Kubernetes 경로까지 차단했다고
주장하지 않는다. 실제 유지보수 전에 기존 클러스터 admission guard, 영향 범위의 발행 명령,
구세대 host 실행 경로와 현재 장치 재수용을 함께 검증해야 한다.

## 연결한 실제 제품 경로

| 경로 | 격리 시 동작 | 유지하는 경계 |
| --- | --- | --- |
| 사용자 추론 prepare | PlacementBinding 검증 뒤, 기존 미전송 예약 교체/새 admission 전에 거절 | 원래 예약·hold·audit 불변 |
| 공식 route start | 새 시작 의향을 쓰기 전에 거절 | 같은 key의 과거 응답은 이력 조회일 뿐 새 전송 아님 |
| 등록 worker eligible | 격리된 Create는 외부 runtime 확인 전 건너뜀 | Delete에는 이 필터를 쓰지 않음 |
| 공통 worker 최종 Create | 같은 현재 group 잠금에서 다시 확인, issue 전에 건너뜀 | 다른 그룹 Delete/정리를 굶기지 않음 |
| runtime permission/program/member | 새 실행·device-allow·새 deadline/helper를 거절 | caller의 Owned phase도 예외 아님 |
| 사고/유지보수 GET | launch_quarantine 요약을 현재 조회 | native fence/장치 재수용은 false |

runtime permission에서 허용하는 원래 정리 조회는 `state`, `terminate`, `kill`, `delete`,
`device-deny`, `deadline-stop-anchor`, `deadline-stop-timer`, `deadline-stop-helper`뿐이다.
기존 현재 관리자·프로젝트 권한과 원래 binding/reference 검사, native provider의 원래
lease/자원 신원 검사는 모두 유지한다. 이 조회가 실제 kill/deny/반환을 수행하거나 승인하지 않는다.

정상 launch가 거절되어도 기존 노드 source의 과거 원문 ingest를 철회하지 않는다.
정리·관측·이력 보존에 필요한 경로를 임의로 잃지 않으며, 새로운 allocation/물리 반환 증거를
사고 격리 상태에서 만들어 주지도 않는다. 중앙 usage/release·원장·Credit·quota는 변경하지 않는다.

## 재시작과 해제

격리는 메모리 bool이나 timeout에 의존하지 않는다. 원래 불변 사건이 계속 근거이며,
source 교체·권한 복구·새 namespace·다른 사용자 그룹으로 해제되지 않는다. 현재 증분에는
격리 해제 API가 없다. 후속 공식 사고 종결은 실제 구세대 차단·현재 장치 재수용·독립 심사와
중앙 원자 처리를 확인한 뒤 같은 사건을 참조하는 명시적 종결 projection으로 연결해야 한다.
사고 종결 후에도 원래 실행을 새 정상 실행으로 부활시키면 안 된다.

기존 `Inventory`의 namespace/agent 조사·clear 계약은 다른 범위이며 이 노드 사고 계약으로
우회하거나 대체하지 않는다. 모든 일반 batch/Kubernetes 경로가 이 함수만으로 보호된다는
주장도 하지 않는다. 호스트·클러스터 제어와 물리 장치 재수용은 남은 실제 수용 조건이다.

## 시험과 실제 수준

새 `/tmp` PostgreSQL·실제 중앙 API/잠금으로 시험하고, runtime/native/장치는 합성 fixture다.
다중 그룹은 Unknown 발생 전에 준비한다. 같은 tenant의 Unknown 이후 새 예약을 막는 기존
`CreditExposureUncertain`을 완화하거나 SQL로 지우지 않는다. 추가 합성 quota cap은 이 격리
경로를 시험하기 위한 fixture일 뿐 실제 GPU 용량/권한 증거가 아니다.

[최종 검증 기록](../evidence/incident-launch-quarantine-2026-11-04.json).
고정 관련14전체파일 **328수집/실행/통과**·신규37·실패/오류/skip/중복0이다.
두 로컬 pytest 프로세스의131/197건을 정확 수집/JUnit ID와 대조했고,
제품·script·TEST·SQL/lock의 전후2,298 SHA 불변을 확인했다. Ruff/format7·mypy6을 통과했다.
전체 **35,209수집만/전수 실행·통과0**·이전35,172 ID 보존이며 과거 통과는 가산하지 않았다.
원래92 SHA쌍·SQL001..067/lock·원본11/동결45·보존35DB 비기동/잔여 임시PG0을 감사했다.
이번 실제 cluster 조회/설치·사고 접수·host/GPU/reboot·회계 쓰기는 없다.

예비 실패는 API 오류 envelope의 TEST 접근 오류, Unknown 발생 뒤 두 번째 예약을 만들던
fixture 순서, 이전 실행 deadline을 복사한 placement fixture, 사용자 profile을 지원하지 않는
시험용 LWS adapter 선택이었다. 기존 Credit/placement/runtime 계약은 완화하지 않았다.
준비 순서를 고치고 명시적 합성 객체 영수증으로 worker 분기를 검증했으며 예비 통과·중단을
최종 고정 수용 수에 더하지 않는다.

## 다음 필수 작업

현재 driver/runtime 장치 소유권 재수용의 긍정 증거와 독립 최종 심사·중앙 운영 부담/hold·quota
원자 사고 처리를 완성한다. 필요한 전체 공급·내구 key·보존 DB/원문 backup/복구 준비·기존 승인
영향 대조 후 같은 장치 실제 사고 복구를 수용한다. 이어 새 사용자 GPU의 비영 정상 정산·
다중노드 → 동일 설치 P2 → P3/RC를 마친다. 중앙 격리만으로 실제 GPU 수용을 선언하지 않는다.
