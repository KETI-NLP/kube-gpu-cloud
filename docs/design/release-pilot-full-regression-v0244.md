# v0.244 — 최신 전체 회귀와 첫 배포판 수용 감사

2026-09-30 KST. 시험 기준 commit `d1b42b9104550cc6bddd00da32c1fd4a71ef4587`, source/actual v0.244/schema062.
[현재 상태](status.md) · [직전 actual](release-pilot-unknown-admission-v0244.md).

## 범위와 원본 고정

직전5,318건은 과거 unchanged 전체5,306과 신규8+4의 비중복 커버리지였으며 한 번의 최신 full 실행은 아니었다.
이번에는 현재276파일/5,318건 전체를 다시 수집하고 sorted 파일 `[i::4]`의 네 비중복 shard(각69파일)로 실행했다.
파일 목록은 newline 없는 join으로 SHA `56b88e8f782307e92e8c883c51cc658a09be5530425d5b826da186ae79655590`에 고정했다.
제품/packages·tests·scripts·API·lock/pyproject915파일의 source manifest SHA는
`537860625e3bb4e2ba2f74e171423b507718a7d145eb41a0929a664b3fd7bbc4`다. 모든 shard 종료 뒤 같은915파일 byte hash를
다시 확인했고, 실행 중 제품/시험 변경은 없었다. 수집1.37초, 실행 시작12:04:05 UTC다.

각 shard는 새 `/tmp` PostgreSQL fixture만 사용한다. 보존35DB 시작/migrate, 실제 cluster·host observer·GPU·managed DB·
현재 Credit/예약·기존 Unknown에는 접속하거나 변경하지 않는다. coordinator의 live process/session과 각 pytest PID를 확인해
실행 중/terminal을 구분한다. timeout 또는 로그 파일만으로 중단을 가정하거나 새 cohort를 재시작하지 않는다.
실제 terminal exit/summary와 source hash 대조를 완료한 뒤만 전체 실행/통과 수를 기록한다.

## 실제 완료 결과

[전수 실행 증거](../evidence/local-full-regression-v0244-2026-09-30.json)의 수집/실행/통과는 각각 **5,318/5,318/5,318**이다.
네 shard는 순서대로1,391/1,144/1,375/1,408건이며 모두 exit0, 실패·오류·건너뜀0, 각 경고2다.
중복 집중 시험은 합산하지 않는다. 12:52:09 UTC 종료, 전체 wall2,884.45초이며915파일의 byte hash가 정확히 보존됐다.
Ruff와 format821파일·제품 mypy438파일·compileall·OpenAPI·PodResources/NRI proto도 다시 검사했다.
최종 design268요구/11원본hash/3,017링크와 diff 검사도 통과했다. 시험 fixture/복원 child directory와 해당 PostgreSQL·
owner proxy·이번 API/DB port-forward process는 잔존0이며 원본 backup/private 로그·receipt는 보존한다.

별도12:39:21 UTC actual read-only 감사에서 제품4개 current generation/Ready/restart0과 scope worker generation25/Available1,
새 빈 scope Unknown/revision23·known11 UID 보존·route10 부재, 기존 namespace UID를 확인했다.
verify-full READ ONLY DB는 schema62·예약/hold Released4/Unknown1·usage/ledger0으로 직전과 같았다.
기존 배포 ExecutionUnknown/revision6·group ApiAbsent, 새 미발행 draft Stopped/revision2도 그대로다.
이는 조회 시점의 상태이지 이후 상태 또는 API 부재에 따른 physical release 증거가 아니다. 이번 actual 쓰기는0이다.

## 첫 배포판 완료 감사

아래 판정은 [P1/P2/P3 종료 조건](pilot-release-plan.md)과 [상세 티켓](../handoff/sol-development/04-remaining-work.md),
최신 actual 기록에 근거한다. 로컬 suite 성공은 해당 실제 gate의 증거를 대신하지 않는다.

| 필수 gate | 현재 증거 수준 | 완료를 증명하려면 필요한 것 |
| --- | --- | --- |
| P1-O1/O2 source 신원·내구 raw/head/ACK·재전송/currentness | 로컬 계약/실패/경쟁/재시작 구현, actual image·CPU source 준비 이력 | approved exact Secret/7객체와 bounded NRI lease, fresh actual Configure/Synchronize·raw/head/ACK·Gap/replay/restart·동일 inode 독립 원복 |
| P1-O3 allocation/fence→usage/release·원장/Credit | 기존 중앙 adapter/validator·원자 정산 경로와 fixture 수용, actual 기존 Unknown1 보존 | 양 rank actual allocation·runtime raw·독립 fence/deadline/physical-release, current publisher/reviewer와 같은 UoW 정산/잔액 대조 |
| P1-V1/V2 CPU/GPU | 과거 actual CPU 부분 수용; 최신 같은 설치의 reserve409, GPU gate 미수용 | 지원 노드/엔진의 실제 양 rank 결과·원문·진척/ETA·stop/drain/장애·현재 source 기반 정산, 타 작업 영향 없음 |
| P2 offline/TLS/DB/bootstrap/OIDC | 실제 v0.244 image/import/ref/content/GPU0 smoke/4개 rollout, dedicated PostgreSQL/schema062·OIDC 시험 issuer와 scope/route 이력 | 문서만으로 새 동일 설치의 operator→사용자 학습/추론→보고/제한 kubeconfig→철회/중지/정산, 실제 재시작 복구 |
| P2 restricted kubeconfig | 기존 구현과 과거 수용 이력 | 현재 같은 설치/attempt/UID에서 발급·logs/watch·현재 권한/만료·철회와 다른 프로젝트 접근 거절 |
| P3 지원 범위·부하/장애·managed restore | 로컬 compiler·quarantine/disposition/dump/restore·회귀 구현, dedicated pilot은 managed가 아님 | 실제 target/custody/retention/RPO/RTO, 한 설치의 지원 규모·시간/동시 사용자/DB-worker 장애·upgrade·독립 backup/restore·credential/epoch 회수 |
| P3-RC 최신 전체 회귀·artifact·runbook | 최신5,318/5,318 전수 통과·source915 일치; current offline artifact·정적 gate | 로컬 전수 회귀는 완료, 설치/운영/복구 actual 필수 gate·알려진 제한을 포함한 최종 수용은 미완료 |

이번 [실제 보존 backup의 격리 local restore](release-pilot-backup-local-restore-v0244.md)는 당시061 archive를 새 `/tmp`에
실제로 복원하고 기존 migrator의061→062/멱등 재실행 전후142테이블·4,158,471행·sequence6과 회계/위험집합을 보존했다.
현재062 데이터의 새 backup이나 managed target/role/ACL·외부 artifact·RPO/RTO·현재 Unknown1 복원은 아니다.
이 실제 backup은 usage/ledger0이므로 비영 청구를 갖춘 populated operational graph를 증명하지도 않는다.

전체 제품 완료는 **미증명**이다. 현재 승인 대기는 정확한 source signing private key의 전용 system Secret/7객체·NRI lease/
원복 범위와, 중앙 group/reservation0인 새 admin scope `7d0cf8c4-e32b-4472-b027-4be4867be7d2`의 Unknown 상태 exact11 UID
cleanup이다. 기존 실행반환 Unknown scope `3e0e441e-06ae-49b1-b412-5f6eefdfaf18`의 예약/Credit1은 다른 대상이다.
안전 검토에서 차단한 쓰기를 재요청·다른 신원/경로로 우회하지 않는다. 전체 로컬 시험 handle은 terminal exit0으로 종료했다.

## 다음 작업의 조건

새 source session의 성공은 과거 실행의 누락된 allocation/runtime/반환 이력을 소급 증명하지 않는다. 실제 validator는
group/attempt/rank/allocation generation·원문/연속 head·current source를 대조하고 release 후보도 적격 usage 후보를 요구한다.
과거 자료가 없으면 `04`의 O3 규칙대로 기존 Unknown을 보존한다. 새 source 설치·서명·ACK·API404·Pod 부재·scope TTL로
과거 hold를 해제하거나 숫자0 사용량을 만들어 넣지 않는다. 회계기를 새로 만들거나 다른 프로젝트로 같은 차단을 우회하지 않는다.

따라서 다음 필수 진행은 승인된 exact source의 실제 transport/currentness 수용과 독립 authority 자료의 적격성 확인이다.
기존 Unknown 복구는 **필요한 실제 이력이 있는 경우에만** 중앙 reviewer 경로로 수행한다. 그 뒤에도 새 사용자 여정은 현재
권한·예산·TTL·UID·프로그램·source부터 다시 pin하고 P1→P2→P3 실제 종료 조건을 순서대로 수용한다.
H200·선택 웹 UI·임의 규모 확대나 새 기능은 이번 종료 조건에 추가하지 않는다.

## 다음 turn 실행 전 차단 확인

기준 `808c6d9` 이후 현재 schema062 actual Unknown1까지 포함하는 backup/격리 local restore를 독립 대안으로 준비했다.
verify-full READ ONLY exported snapshot으로 source와 dump를 같은 MVCC에 묶고 worker pause 없이 모든 row/이력·회계·위험집합,
관측한 sequence를 대조하는 계획이다. 그러나 전체 DB의 민감 데이터 반출 및 exact private `/tmp` 목적지에 대한 명시 승인이
없다는 안전 검토로 실행 전에 거절됐다. source snapshot/dump/receipt/복원 fixture가 없음을 확인했으며 실행/변경0이다.
현재 backup을 수용했다고 기록하지 않는다. 과거 actual archive 복원과 전수 회귀의 완료 결과만 유지한다.
기존 source/새 빈 Unknown scope 권한 대기가 세 연속 goal turn에서 유지됐고 이 독립 대안도 차단돼 현재 안전하게 수행할 필수
actual 단계가 없다. 필요한 구체 승인 또는 외부 상태 변화 전에는 전체 목표를 달성했다고 표시하거나 같은 검증을 반복하지 않는다.
