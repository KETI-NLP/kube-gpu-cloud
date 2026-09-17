# 장애 처리·백업·복원·운영 경계

2026-09-16 / WP-06·07·16·18. 모든 표는 설계이며 장애 주입 결과가 아니다.

| 장애/경합 | 신규 접수·승인 | 기존 실행·표시 | 복구 완료 증거 / 시험 |
|---|---|---|---|
| API 재시작/응답 유실 | 같은 key로 재요청 | worker/agent 지속 | DB operation/outbox 1개, 동일 ID / AT-17 |
| worker claim 직후 crash | lease 후 재claim | desired 지속 | epoch CAS, 중복 명령 무효 / AT-17 |
| 외부 create 성공 후 ACK 유실 | owner UID 조회 | 기존 객체 채택 | 동일 UID 한 실행, 타 소유 충돌 격리 / AT-17 |
| DB 장애 | 새 의도/승인/예산 갱신 503 | 기존 grant 로컬 제한, 중앙 stale | DB 복원·outbox replay·원장 대조 / AT-16·18 |
| 중앙 연결 단절 | 신규 실행/증액 보류 | 로컬 deadline; health Unknown | snapshot+누락 사건 정합화, 중복 attempt 0 / AT-16 |
| agent 한 replica/전체 중단 | 로컬 신선성 부족 시 보류 | 지속 Execution·runtime 제한 | writer epoch 승계, watch relist, 시간 상한 유지 / AT-08·17 |
| Kubernetes API 단절 | 신규 실행 불가 | 마지막 관측 유지; 즉시 stop 보장 불가 | 재연결 전체 owner graph/할당 확인 / AT-16 |
| node/rank 상실 | 해당 pool 신규 배치 차단 | group degraded, 반환 Unknown | 실제 종료/fencing→checkpoint resume / AT-04·12 |
| OIDC/키 제공자 장애 | 검증 불가 token 거절, 새 권한 부여 금지 | 이미 검증된 로컬 grant까지 | 제한된 키 cache TTL, 재검증·철회 확인 / AT-18·54 |
| registry/storage 장애 | 준비/admission 보류 | 재시도 제한, 정상 checkpoint 보존 | version/digest·완료 manifest 검증 / AT-18 |
| 로그/metrics collector 장애 | 핵심 API 유지, 관측 backpressure | ETA Unknown, 일괄 kill 금지 | watermark replay, 필수 이벤트 누락 대조 / AT-07·19 |
| 정책 변경/취소와 승인 경쟁 | 같은 guard/workload lock | 최신 generation 유지 | 늦은 create/승인 거절, 기존 회계 보존 / AT-17·48 |
| 결과 저장 실패 | 후속 소비/배포 차단 | 계산 성공과 공개 실패 분리 | bytes 검증 후 publish만 retry / RV-09 |
| 장치 정리 실패 | device/node quarantine | quota/회계 provisional 유지 | 권한 있는 실제 반환 검사 / AT-54 |

## 백업 일관성과 복원 순서

백업 manifest에는 DB recovery point/LSN·schema version, 불변 object version 목록과 완료 manifest, policy/runtime/template revision, signing key **참조와 복원 방법**, 철회/tombstone journal의 외부 고수위, cluster dispatch epoch를 기록한다. credential bytes를 일반 진단/문서 묶음에 넣지 않는다. DB-only backup이 artifact bytes를 복구한다고 주장하지 않는다. RPO/RTO와 보존은 ENV-11 미정이며 실제 restore drill로 측정한다.

복원은 격리 namespace/네트워크·`recovery_mode=true`에서 API read-only, worker dispatch off, agent grant 갱신 off로 시작한다. DB/objects/keys를 manifest 시점에 맞추고 누락·불일치를 기록한다. 복원 전 별도 보존한 최신 철회 journal·IdP 비활성 계정·운영 policy를 대조한다. 대조 불가 계정/credential은 기본 비활성·격리한다. 과거 backup의 권한을 그대로 유효화하지 않는다.

실제 cluster의 Execution/owner UID/epoch/할당 snapshot을 읽고 과거 DB와 대조한다. DB에 없는 실행은 orphan investigation, DB에만 있는 실행은 missing evidence로 두며 자동 재생성/삭제하지 않는다. 새 dispatch epoch를 조정하고 모든 agent가 이전 epoch의 신규 명령을 차단한 것을 확인한다. 기존 실행을 중복 시작하지 않고 관측/제한 상태를 먼저 재구축한다. 원장 open interval·잠정 entry·완료 object를 정합화한다. 운영 담당의 점검 기록 후 API 변경→기존 실행 제어→새 admission 순으로 해제한다.

최신 epoch/철회 journal도 상실했다면 실제 실행 전수 확인과 신원 재등록을 요구하는 수동 복구 상태다. DB가 정상 기동됐다는 이유만으로 복구 완료를 선언하지 않는다. 목표는 AT-12·16·17·20 및 RV-10의 격리 복원 시험이다.

## 업그레이드·삭제·비상 경로

API/agent/report 계약은 초기 같은 protocol major, server current와 직전 minor의 읽기/명령 호환을 목표로 하고 실제 릴리스별 시험표를 만든다. 지원 외 버전은 명확히 거절, 오래된 실행의 종료/조회 경로는 업그레이드 전 보장한다. DB migration은 단일 runner lock, expand→공존→전환→contract. Helm rollback이 DB/CRD storage version을 자동 복원하지 않는다. CRD conversion과 storedVersions 전환은 별도 검증한다.

uninstall 기본은 DB/PVC/원장/자산 유지. 실행이 있으면 무조건 삭제하지 않고 종료/보존 계획을 보여준다. 완전 삭제는 대상/영향을 명시하는 별도 운영 절차다. node drain은 admission 차단→예고→저장/drain→반환 확인→정비→검사 후 복귀; 전원 제어를 제품 기본 기능으로 가정하지 않는다.

비상 경로(EX-59)는 후속 채택: 선언된 OIDC/API 장애에서 범위·시간·행위 제한된 별도 신원으로 진단/stop만 수행하고 로컬 보호 감사 기록을 복구 후 전송한다. 이 경로로 새 GPU admission이나 quota 증액은 제공하지 않는다. Kubernetes control plane까지 상실하면 원격 즉시 종료를 보장하지 않는다. 인프라의 수동 fencing 절차와 책임자를 별도로 둔다.

## 규모와 운영 통과 입력

현재/성장/상한 프로파일마다 사용자·노드/GPU·동시 실행/대기·rank 수·API RPS·보고/초·로그 bytes/초·series cardinality를 입력한다. API p95·취소 접수/실제 반환 지연·oldest outbox·agent lag·DB lock wait·필수 사건 유실·원장 차이를 측정한다. 관리 서비스의 CPU/RAM/priority와 DB/IdP/DNS 용량을 학습과 분리한다. 후보 API p95 2초/상태 30초는 인계의 예시로만 유지하고 규모 합의 전 합격 기준으로 쓰지 않는다. 목표 미정이면 성능/운영 출시 gate는 미완료다.

## v0.17 구현 참조

보존된 전체 rank의 version2 독립 서명 복구의 현재 구현과 제한은 [v0.17 계약](group-recovery-reporting-contract.md)을 따른다. 기존 미래 설계를 모두 구현한 것으로 표시하지 않는다.

## v0.22 구현 참조

[agent 장애 경계 계약](failure-boundaries-contract.md)의 local 오류 격리·inventory·늦은 생성/재연결 시험을 추가했다. 실제 node/network partition·운영 fencing·독립 물리 deadline은 별도 미완료 gate다.
