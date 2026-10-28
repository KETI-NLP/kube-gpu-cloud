# v0.621 — 원래 실행 확인 실패와 중앙 stop 복구의 조건 분리

후속 [부분 admission 보정](partial-admission-central-stop.md)은 prepare/group 수신 뒤 전체 admission 응답이 유실된 경우도 같은 sequence의 취소 전용 receipt로 연결한다. 아래 초기 구현의 “전체 admission 반환 필요” 제한은 그 범위에서 보정됐으며, 실제 group receipt 미수신·새 owner/FD 채택·물리 반환/과거 Unknown 해제 제한은 유지한다.

기준 `7fdba73` / DB schema062. [v620 내구 준비](first-bootstrap-durable-journal-v0620.md)에 이어 P1-O3/R2의 발행 후 실패 경로를 기존 중앙 stop에 연결한다. 같은 TITAN RTX·GB10 두 노드를 사용하며 새 GPU/클러스터는 필수가 아니다.

## 구현 계약

기존 `OriginalServingSequence`와 `FirstPilotDriver`에 명시적인 `observe_originals_once`, `stop_group_once`, `observe_stop_once`를 연결했다. 새 상태 권위·원장·회계기·worker·host observer를 만들지 않는다. 수명 내 관찰은 같은 원래 port를 사용하며, current 실패를 닫힌 `originals-unverified` 단계로 내구 기록하고 새 native 진행을 차단한다. 예외 원문·비밀은 기록하지 않는다. timeout은 프로세스 사망이 아니며 같은 port에서 재관찰할 수 있다. 재관찰 성공이 새 실행을 자동 재개하지는 않는다.

중앙 stop은 원래 admission이 반환한 deployment/group receipt를 불변 pin으로 고정한 실행에만 연결한다. 현재 중앙 group→deployment→group 조회에서 exact ID를 대조하고, 호출자가 지정한 현재 revision·idempotency key로 기존 사용자 `:stop`을 호출한다. intent는 효과 전에 기존 exclusive/fsync transcript에 기록한다. 원래 host current 실패를 이 중앙 복구의 전제조건으로 다시 요구하지 않는다. 권한·CAS·멱등성·회계 판단의 권위는 중앙 API의 기존 원자 경로에 있다.

stop은 수명 내 한 번만 시도한다. 응답 유실·권한 거절·CAS 경합·interrupt는 같은 원본과 불변 intent를 보존하고 자동 재전송하지 않는다. 후속 관찰은 GET만 사용한다. 중앙 stop 뒤에도 이미 활성화한 같은 원래 native의 최소 rollback/restore는 기존 조건으로 가능하지만, current 상실을 이유로 다른 PID/FD를 발견·채택하거나 원복을 성공했다고 추정하지 않는다. 새 driver를 과거 transcript 위에서 재시작하지 않는다.

## 서로 다른 복구 결과

| 실제 중앙 상태 | 기존 stop 결과 | 이번 도구가 하지 않는 판단 |
| --- | --- | --- |
| 중앙 Create 미발행 | 기존 Unissued 취소/Stopped·원자 hold 해제 | 로컬 owner loss를 물리 반환 증거로 제출하지 않음 |
| 중앙 Create 발행/UID 확인 | 기존 stop/Delete→ApiAbsent여도 ExecutionUnknown·hold/예약 유지 | API404·CPU 종료를 GPU 반환/fence로 해석하지 않음 |
| stop 응답 유실 | 같은 group의 현재 상태를 GET 관찰 | 효과 재전송/새 key로 자동 재시도하지 않음 |
| current 권한 철회/CAS 변경 | 중앙에서 거절·원래 회계/감사 보존 | 원래 host 상태나 과거 권한으로 우회하지 않음 |

수명 내 supervision과 explicit 중앙 복구 연결이지, 원래 부모 자체가 죽어도 생존하는 독립 host guardian을 완성한 것은 아니다. admission 응답 자체가 유실돼 known group receipt가 없으면 이 도구는 ID를 추측하지 않는다. 기존 공식 API/CLI와 실제 불변 중앙 이력으로 복구를 진행해야 한다. 실제 native 설치 이후의 독립 physical/fence/GPU 복구·적격 정산 조건은 그대로 남는다. 과거 Unknown180을 소급 해제하지 않는다.

## 검증과 실제 경계

새 /tmp PostgreSQL·실제 로컬 API/client/worker에서 Unissued 취소와 Issued Unknown·UID 조건부 Delete·권한 거절·CAS 경쟁·응답 유실·비영 ledger 생성 없음·hold/예약 보존을 시험한다. original/kernel/Kubernetes 양성은 명시적 TEST이고 CPU Popen/pipe는 실제 로컬 시험이다. 상세 수집/실행/JUnit/source pin·예비 실패는 [증거](../evidence/original-failure-central-stop-v0621-2026-10-13.json)에 기록한다.

이번 실제 cluster/host/GPU/새 installation/admission mutation은 없다. 마지막 실제 제품 source b401f05/image616과 로컬 설치자 변경을 구분한다. SQL001..062·uv.lock·원본11·동결 자료·역사적 원문과 보존35DB를 유지한다. 첫 배포판은 미완료다.

다음은 **같은 두 노드의 실제 current 제어 provenance·prospective physical/native gate와 기존 independent recovery 입력 연결**이다. 부모 전체 상실 후의 복구를 원래 journal·독립 authority 경로로 검증하고, old pilot/Unknown·DB/원문 보존 및 수용 예산/자격 분리 경계에서 실제 P1 통합 실행한다. 실제 NRI/raw/headACK/current·GPU·독립 반환·기존 중앙 비영 정산/다중 노드→그 동일 설치 P2 사용자/설치/복구→P3 운영/RC·고정 source 전수가 필요하다. 마친 공급/RBAC/로컬 준비를 반복하거나 선택 기능을 추가하지 않는다.
