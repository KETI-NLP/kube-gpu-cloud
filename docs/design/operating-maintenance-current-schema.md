# 유지보수 준비의 현재 schema 연결과 migration 시험 보정

2026-10-31 · 기준 `9c0fb8a8` · v0.829 후속 · schema066.
[검증 기록](../evidence/operating-maintenance-current-schema-2026-10-31.json) ·
[직전 초기 공급/전환 보정](operating-access-supply-current-schema.md).

## 확인한 원인과 변경

전체 회귀의 migration-owner 시험에서 `verify_pilot_role`이66을 반환했는데 시험이64를 기대했다.
운영 migration은 현재66까지 정상 적용됐으며 이를 낮추거나 SQL을 수정하지 않았다.
시험의 역할 확인을 공통 `SCHEMA_VERSION`에 연결하고 완료 journal 네 곳을
단순 개수 비교 대신 `database.expected_migrations()`와 **이름·checksum 전체가 같은지** 비교하도록 보강했다.
빈 DB·062/063/064 기존 prefix에065/현재066의 업그레이드·동시 재실행 두 경우를 추가했다.
기존062 snapshot과 SQL064 직전 중단/063 완료 prefix/명시적 복구 시나리오는 그대로다.

공동 점검에서 `prepare_release_pilot_credentials.prepare`와
`prepare_release_pilot_archive.prepare`의 현재 입력 조건도064로 고정된 것을 확인했다.
두 비교를 기존 공통 `SCHEMA_VERSION`으로 연결하고 정상 자격 fixture도 현재 버전을 사용한다.
현재066만 수용하며61..65/미래67은 키 해석·생성 또는 private CAS 생성 전에 거절한다.
자동 migration·plan 변환·과거 불확실한 이력의 재기준화는 없다.

AST 검토로 두 operator의 비교·상수 import 외 전체 코드가 같음을 확인했다.
현재 권한/소유자·UID·CAS·원래 이력·개인키 보관·기존 분리 DB 역할·정확한 PVC/profile 검사와
중앙 usage/release·원장·Credit 경로는 유지한다. 새 회계기나 물리 반환 권위는 만들지 않았다.

별도 archive 자식 시험은 자체 `PYTHONPATH`가 부모의 시험 의존 경로를 지워 `pytest` import에 실패했다.
TEST 코드에서 기존 repo/tests 경로 뒤에 **상속받은 경로를 보존**하도록 했다.
자식의 exit77·같은 private plan/intent 재개·Secret 재전송 없이 API만 한 번 갱신하는 시험 동작은 그대로다.
생산 프로세스의 환경·의존성·실행 경로를 바꾸지 않았다.

## 실제 시험과 수집 수

최종 관련 **11전체파일 408수집/408실행/408통과**, 실패/오류/skip/잔여 TMP PostgreSQL0이다.
migration 소유자/동시 lock/실제 자식 종료·자격 회전/권한 거절·archive CAS/재시작·
분리 역할·설치/upgrade·복원/권한 catalog 시험을 포함한다.
TLS/HTTP·실제 PostgreSQL 프로세스는 로컬/새 `/tmp`만 사용했으며 Kubernetes 효과는 TEST다.
GPU 실행·실제 자격 회전·실제 PVC 변경이나 실제 클러스터 수용이 아니다.

신규14개는 migration prefix065/066 두 경우와 자격·archive 각각61..65/67 거절 여섯 경우다.
전체 **33,818은 수집만**이며 직전33,804 ID를 유지하고 정확히14개 추가했다.
최종 시험과 최종 수집 중 각각 같은4,689파일 SHA를 유지했다.
Ruff check/format6파일·mypy operator2파일(import 추적 제외)·diff 검토를 통과했다.

직전9c 전체는 **33,804수집/3,982 call/3,981개 준비·실행·정리 통과/실패1**이었다.
실패는 위 `66 == 64` 기대값이며, 원래16개 worker 모두 terminal·TMP PG0·수정 전 source 동일을 확인했다.
그 결과·phase log·105참조 검증을 보존하고 최신 통과로 이월하지 않는다.
첫 관련 실행의 **408실행/407통과/자식 경로 실패1**도 보존하고 최종408에 더하지 않는다.
준비만 끝난 항목이나 JUnit entry를 통과 수로 대체하지 않는다.

근거는 비공개 `.local/regression-evidence/operating-migration-owner-expectations-20261031/`에 보존한다.
다음 전수는 이전 실행에서 미검증이던 **파일을 먼저** 실행하되 파일 내 시험 순서는 그대로다.
현재 전체33,818 ID를 빠짐없이 한 번씩 선택하고 이전 소스 통과는 합산하지 않는다.
실패를 일찍 확인하기 위한 실행 순서 조정이며 범위 축소나 새 배포 gate가 아니다.

## 보존과 다음

제품933파일 SHA `3ab4e1747590dbb9fe8a0d2a55ca9aab2b5dce4323ea042ebd18a4920c4b4657`·
SQL001..066·uv.lock·원본11·동결45를 보존했고 보존35DB를 시작/migrate하지 않았다.
이번 실제 cluster/자격/PVC/DB/RBAC/host/GPU/Unknown 변경과 이미지 빌드/import는0이다.
새 actual metadata 조회도 수행하지 않았으며 이전 읽기 전용 결과를 새 실제 실행 증거로 올리지 않는다.

다음은 검토·커밋·고정 소스 전체 회귀와 **P1-O3/R2**의 앞선 scoped 권한 교체 범위 확인이다.
기존 렌더/원래 UID/current·정확 replay·같은 Draft/scope/gateway의 member 읽기/placement/catalog·
예약 전 원래 소비자 handoff → 실제 NRI/source/raw/archive/headACK/current/유실·재전송·재시작/
GPU/LWS/TLS·운영 종료/독립 심사·기존 비영 원자 정산/다중노드 →
동일 P2 공식 사용자·worker 여정 → P3 배포·장애·복구/RC가 남아 있다.
더 높은 kubeconfig·완료 설치 반복·선택 기능을 새 gate로 추가하지 않는다. 첫 배포판은 미완료다.
