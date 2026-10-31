# 초기 접근 공급·런타임 전환의 현재 schema 연결

2026-10-31 · 기준 `f90a96c1` · v0.829 후속 · DB schema066.
[검증 기록](../evidence/operating-access-supply-current-schema-2026-10-31.json) ·
[직전 공개 코드 보정](operating-gateway-public-code-owner.md) · [실제 R2 gateway](operating-r2-gateway-acceptance.md).

## 원인과 수정

전체 회귀에서 정상 초기 공급 준비가 `AccessSupplyInitialCurrent064Required`로 거절됐다.
현재 설치물과 공통 `deployment_config.SCHEMA_VERSION`은066인데,
`run_pilot_access_supply.prepare_plan`과 직접 소비자인
`pilot_access_runtime_transition.build`에 `schema_version == 64`가 남아 있었다.
운영 도구의 오래된 버전 고정이며 Kubernetes 권한이나 GPU 드라이버 문제가 아니다.

두 조건을 기존 공통 `SCHEMA_VERSION`으로 연결했다. 초기 공급 오류도
`AccessSupplyInitialCurrentSchemaRequired`로 바꿨다. 현재066만 수용하고61..65·미래67은 거절한다.
자동 migration이나 과거 plan/journal 재작성은 없고, 구버전 schema 갱신을 이 경로로 우회하지 않는다.
AST 대조로 이 비교·오류 이름·상수 import 외의 두 operator 전체가 동일함을 확인했다.
기존 시험 함수/class 본문도 그대로이며 새 검증13개만 추가했다.

현재 권한·UID/resourceVersion CAS·원래 CREATE/ReplaceIntent·불변 이력·멱등 replay·
응답 유실 시 원래 intent 복구·공유 Secret/다른 worker 보존을 유지한다.
새 회계기·자격·DB·source·allocation/fence 권위는 만들지 않았다.

## 시험과 이전 결과 구분

최종 **11전체파일 400수집/400실행/400통과**, 실패/오류/skip/잔여 TMP PostgreSQL0이다.
초기 공급·reader 회전·런타임 전환·worker 복구·DB 재시작·cluster 철회·TLS·분리 DB projection의
기존 실패/경쟁/자식 재시작 시험을 포함한다. Kubernetes 효과는 TEST runner,
TLS/HTTP는 로컬, DB는 새 `/tmp` fixture다. 시험 이름의 `live`/`REAL`은 실제 클러스터/GPU 증거가 아니다.

신규13개는 현재 입력/원래 데이터 보존1개와 초기 공급·전환 각각61..65/67 조기 거절6개다.
잘못된 schema는 접근 입력 또는 release/runtime 처리 전에 거절된다.
전체 **33,804는 수집만**이며 직전33,791 ID 유지+정확한13개 추가를 대조했다.
보정 소스의 전수 통과는 아직 없다. 최종 시험 중 같은4,687파일 SHA를 유지했다.
Ruff check/format4파일·mypy operator2파일(import 추적 제외)·diff 검토를 통과했다.

| 대상 | 실제 결과 | 구분 |
| --- | --- | --- |
| f90 최초 전체 | 33,791수집/2,686 call/2,685통과·복원 CLI 실패1/TLS skip3 | 자식 개발 의존 경로·기존 TLS 도구를 별도 로컬 시험에서 검증 |
| f90 첫 잔여 재개 | 31,096수집/956 call/955통과·kubectl 경로 실패1 | 기존 client SHA 고정·로컬 TLS fixture 전체35통과 |
| f90 다음 잔여 재개 | 30,119수집/1,314 call/1,314통과·schema 준비 오류1 | 원래8개 terminal/PG0·수정 전 source 동일 |
| 같은 f90의 합집합 | **4,986개** setup/call/teardown 통과 | TLS31·복원7·gateway35의 겹치는 ID 중복 가산0·전수 통과 아님 |
| 초기 공급만 보정 | 394수집/363실행·통과/전환 준비 오류31 | 직접 소비자에 남은064 확인·terminal/PG0 |
| 두 도구 최종 보정 | **400수집/실행/통과** | 현재 소스의 관련 회귀만 수용 |

중간 결과·snapshot·phase log는 보존하고 최종400에 더하지 않는다.
f90의4,986개는 **이전 소스** 결과이며 최신 통과 수가 아니다.
setup만 수행한 항목이나 JUnit entry를 실행·통과로 세지 않았다.
비공개 근거는 `.local/regression-evidence/operating-access-supply-schema-20261031/` 및 연결된 원래 경로에 보존한다.

## 실제 환경과 보존

인증 확인/metadata26호출로 원래3 namespace UID·gateway2 Pod Ready/restart0·native RuntimeClass UID를 재확인했다.
제안 scoped10은 부재·기존 generic10 UID는 유지다. Secret 조회/Pod exec·RBAC/host/GPU/DB/Unknown 변경0이다.
더 높은 kubeconfig 문제가 아니며, 앞선 scoped10 설치/이번 미사용 generic10 원래 UID 철회의 범위 확인은 여전히 잔여다.
재시도/우회하지 않았고 이 metadata 확인은 실제 source/GPU/정산 수용이 아니다.

제품933파일/`3ab4e1747590dbb9fe8a0d2a55ca9aab2b5dce4323ea042ebd18a4920c4b4657`·
SQL001..066·uv.lock·원본11·동결45를 유지했다. 보존35DB를 시작/migrate하지 않았다.
이미지 재빌드/import·node/native 재설치·driver/reset/reboot·과거 Unknown 해제0이다.

## 다음 필수 작업

보정 소스를 검토·커밋·고정한 뒤 전체33,804 ID를 새로 실행하고 이전 소스 통과는 이월하지 않는다.
실제 **P1-O3/R2**의 앞선 scoped 범위 확인 후 기존 렌더/원래 UID로 권한 정합성을 연결한다.
같은 Draft/scope/gateway의 현재성·정확 replay·member 읽기/placement/catalog·예약 전 원래 소비자 handoff,
실제 NRI/source/raw/archive/headACK/current/유실·재전송·재시작/GPU/LWS/TLS·운영 종료/독립 심사·
기존 비영 원자 정산/다중노드 → 같은 설치의 P2 공식 사용자·worker 여정 → P3 배포·장애·복구/RC가 남았다.
완료 준비/설치 반복이나 선택 기능 확대로 종료를 미루지 않는다. 첫 배포판은 미완료다.
