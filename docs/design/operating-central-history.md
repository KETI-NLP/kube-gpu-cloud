# 중앙 사전 pin과 원래 운영 반환 원문 대조

2026-10-30 · 기준 `11fa1b69` · 개발 v0.829 후속 / schema066.
[검증](../evidence/operating-central-history-2026-10-30.json) · [승인한 운영 계약](first-release-operating-contract.md).

## 완료 범위와 수용 경계

원래 실행의 기동 전 선택과 종료 영수증을 **중앙이 알고 있던 원래 서명 prefix**에 연결했다.
중앙 사전 pin·종료 원문 보관/대조·현재 source/head 확인까지의 로컬 구현이다.
**운영 정산 승인·원장/Credit 해제·정산 뒤 claim CAS·실제 GPU/pilot 수용은 아직 미완료**다.
서명·ACK·보관 성공을 물리 반환이나 정산 권한으로 승격하지 않는다.

기존 node/device/NRI·allocation/release source, S1 journal, outbox, 현재 권한 조회를 재사용한다.
원문을 usage로 다시 계산하는 회계기나 새 allocator는 없다. 기존 물리 후보 심사·정산·claim CAS 코드는 그대로다.

## 접수 계약

`POST /internal/v1/runtime-operating-review:retain`은 기존 product operator 인증과 현재 프로젝트 권한,
원래 user LWS binding·generation·rank·target/custody 검사를 같은 잠금/UoW에서 수행한다.
ingest bearer·일반 사용자·다른 scope는 수용하지 않는다. OIDC 제공자에 종속되지 않는다.

| mode | 입력과 조건 | 결과 |
| --- | --- | --- |
| `pin` / `NewAdmission` | `GPUOperatingPolicy`로 끝나는 원래 서명 prefix. `GPUAllocationAttempt`/Open/grant/사용자 기동 전이며 이미 수집된 같은 rank allocation 및 group usage가 없어야 한다. 현재 admission·예약·Credit·source를 재검사한다. | group/rank당 같은 target·원문만 고정 |
| `pin` / `Owned` | 이미 존재하는 pin의 정확한 reference·prefix만 허용 | 복구/재요청일 뿐 신규 선택·grant 아님 |
| `return` / `Owned` | 같은 signer/scope/reference와 사전 prefix를 포함하는 전체 원래 S1. 운영 Close·세 영수증 본문·같은 allocation·현재 등록/source/head/raw를 대조 | 불변 종료 원문 보관, 정산 권한 없음 |

nonce/phase는 재요청마다 달라질 수 있지만 보관하는 reference/journal bytes는 바꿀 수 없다.
서명 전체를 재생하고 원래 pin의 prefix **내용 자체**를 대조한다. 유효한 서명으로 다시 만든 fork도 거절한다.
원래 Close/영수증의 SHA만 제시해서는 부족하다. 이미 수집된 allocation snapshot과 release fact의 원문 hash,
session/sequence/registration digest·Accepted current head까지 같아야 한다. gap/conflict/철회/epoch 변경은 거절한다.
중앙 pin 시각이 원래 Open의 시작 시각보다 뒤인 것도 거절하며, 이를 맞추려고 원래 시작/종료 시각을 수정하지 않는다.

host 선택은 기존 중앙 reader가 있을 때 실제 RPC 응답을 받은 뒤에만 원래 in-memory binding을 설치한다.
응답 유실이면 로컬 policy는 보존하지만 grant를 진행하지 못한다. 같은 prefix 재전송으로만 이어간다.
pin 메타데이터 복구는 실행 허가가 아니다. 소실된 native 준비의 기존 `_lost` 상태를 되살리지 않는다.

인증된 기존 node 제어에 `release-operational-review`를 추가했다. caller가 원문·영수증·새 목적지를 넣을 수 없고,
같은 원래 producer/custody의 journal을 기존 고정 permission origin에 보낸다. API 보관 응답의
`original_history_retained=True` 외 allocation/deadline/physical/settlement/accounting/execution 권한 bit는 모두 False다.

## 내구 이력과 회계 경계

새 SQL066은 `control.runtime_operating_pins`와 `control.runtime_operating_returns`만 추가한다.
기존 immutable trigger를 재사용해 UPDATE/DELETE를 막는다. 첫 pin의 원문과 target은 덮어쓰지 않는다.
동일 요청은 이력/감사를 중복 생성하지 않으며, 현재 권한과 source는 재검사한다.
새 current fact가 생기면 원래 prefix와 이전 보관 transcript를 모두 연장하는 더 긴 S1만 추가할 수 있다.
옛 head는 현재 증거로 재사용하지 못하고, 이전 원문은 보존된다. rank당 pin/종료 원문 합계는 64MiB로 제한한다.
용량·시각·현재성 검사 실패는 거절/hold 보존이며 자동 삭제·timeout 해제가 아니다.

원래 device grant의 deny/group 은퇴와 creator `gpu_claims` 예약 index 삭제는 서로 다른 단계다.
이번 접수는 index를 지우지 않으며, 원장·usage·Credit·호출 slot을 변경하지 않는다.
default 물리 profile 집합에 운영 profile을 추가하거나 옛 Unknown의 basis를 바꾸지 않았다.

## 구현 위치

- evidence: `runtime_operating_review.py` — 폐쇄 wire, 원래 signed replay, prefix/response 대조.
- server: 기존 `RuntimePermissionService`/transport와 새 PostgreSQL `runtime_operating_review.py` — 현재 잠금·source/head/원문·불변 보관.
- agent: 기존 operating selection과 permission remote, 원래 operational producer/node 제어 — grant 전 pin, 종료 journal 보관 요청.
- 설치: schema066 설정·53/62→66 복원 검사, bundle/기존 Secret CAS 갱신·설치/업그레이드 여정의 버전 일치.

배포 도구는 schema065→66 필요 여부를 표시하지만 DB migration을 수행하지 않는다.
DB/route/관측 archive·나머지 Secret 자료와 원래 UID/resourceVersion CAS는 유지한다. 실제 Secret을 변경한 것은 아니다.

## 실제 실행한 검증

| 고정 묶음 | 전체 파일 | 수집 | 실행·통과 | skip |
| --- | ---: | ---: | ---: | ---: |
| 원문/권한/원래 실행/복원 구현 | 24 | 650 | 647 | 3 |
| 후속 schema066 배포 도구 정합 | 4 | 290 | 290 | 0 |
| 고유 관련 ID 합계 | 28 | 940 | 937 | 3 |

신규는 23개(원문 계약22·schema065 선행 배포1)다. 첫 묶음의 focus22/agent288/central94/schema246 중
schema243이 실제 통과했고, native TLS PostgreSQL 도구가 없는 3건은 skip이다. 모든 pytest exit0이며
해당 schema wrapper는 skip 정책 때문에 exit1이다. skip을 통과로 바꾸지 않는다.

두 묶음은 각각 같은4523파일 전후 SHA로 검증했다. 후속 묶음은 배포 script/그 시험 7파일만 달라졌고,
제품 **926파일 `86066c34`는 동일**하다. 이를 최신 단일 소스 전수 수용으로 합산하지 않는다.
전체 **32,412은 수집만 / 전체 프로젝트 실행0**이다. 예비·중단·이전 소스의 부분 통과는 합계에 넣지 않았다.

실제 API/TestClient·새 `/tmp` PG·서명/SQLite/S1·자기 CPU/pidfd/잠금·설치 CLI를 실행했다.
GPU/root/BPF·native kernel 양성은 명시적 TEST 포트다. pin/return 8경쟁, 응답 유실·새 remote,
위조/유효 서명 fork·source 철회/gap·pin 부재·head 갱신과 원문 불변·회계/claim 보존을 확인했다.
초기 phase/signature 예외 처리와 TEST transport/snapshot wrapper/동일시각 멱등 가정을 보정했다.
53/62 TEST 복사에서 새066 이력을 제외할 때는 먼저 비어 있음을 단언한다. 예비 agent 진단 한 개는
기록된 PID/start tick을 확인해 SIGINT로 정리했고 강제 종료나 실제 GPU 작업은 없었다.

새7wheel·고정31의존성의 공식 fresh offline 설치에서 CLI27/import53/recovery help3·설치 bytes를 검증했다.
별도 공식 설치 여정으로 실제 TLS·분리5DB역할·migrate→DB-owner bootstrap→check·멱등을 검증했다.
TLS terminator/PG는 로컬 시험 도구이며 관리 DB/실제 pilot 수용이 아니다. 이것으로 native TLS 도구의 3skip을 대체하지 않는다.
첫 별도 여정은 상대 출력 경로를 거절한 호출 오류였고, 절대 경로 재실행 exit0·새PG pidfile0을 확인했다.

Ruff check/format27 Python 파일·mypy7모듈·diff check와 보존 감사를 통과했다.
SQL001..065·lock·원본11·동결45는 그대로이며 보존35DB는 시작/마이그레이션하지 않았다.
감사176참조 SHA: `a59a6caf285f61f6cf49e30ee0a78b450e8b8336259bbd7733d981f4eae94304`.
실제 cluster/GPU·새 ARM/V6/image 공급은0이며, 이전 실제915/8863·중앙317 기록을 새 버전 수용으로 바꾸지 않는다.

## 다음 필수 P1-O3/R2

보관한 사전 pin·원래 영수증·현재 source/head/NRI·rank를 소비하는 **명시적 운영 body/후보/정산 receipt 분기**를
기존 `ServingMeteringService`의 독립 attest/decide와 원자 usage/원장/Credit 정산에 연결한다.
legacy 물리 body의 전칭 flag를 True로 꾸며 우회하지 않는다. 정산 확인 뒤 기존 claim CAS의 운영 경로를 연결한다.
실패·경쟁·철회·재시작 때 Unknown/hold/slot 보존을 시험하고, 이어 같은 실제 GPU/LWS 비영 정산·지원 다중노드,
동일 설치 P2 사용자 여정·P3/RC·최종 고정 전수를 수행한다. 내부 backing 연구·선택 UI·반복 승인 요청을 새 필수 티켓으로 늘리지 않는다.
