# P3 — 같은 pilot의 worker Pod 복구와 원래 intent 읽기 전용 재개

2026-10-22 / 기준 `7224607` / v0.829 후속 / 실제 schema064·image85c34049 유지.
[현재 상태](status.md) · [검증](../evidence/pilot-worker-recovery-2026-10-22.json) · [직전 접근 수용](pilot-client-go.md).

후속 [DB 재시작·복구 관찰](pilot-database-restart.md)·[검증](../evidence/pilot-database-restart-2026-10-23.json)에서 원래 DB Pod를 같은 PVC의 새 UID06a7eb90으로 교체했다. API/worker Pod UID는 유지됐지만 worker 제품은 현재 restart2다. 아래 DB UID/container/restart 보존은 당시 기록이며 최신 상태와 구분한다.

## 범위와 현재 판단

P1의 원래 실행은 종료됐고 signed Close/보유 FD가 없어 현재 복구 계약을 만족하지 않는다. 완료된 검색·OS·공급·접근 검증을 반복하거나 새 source/tenant/SQL로 과거 Unknown을 우회하지 않았다. 독립적으로 가능한 필수 P3의 **현재 idle worker3 순차 Pod 교체·복구**를 같은 설치에서 수용했다. 이것은 실제 in-flight 장애·GPU 반환·비영 정산·DB 장애·운영 RPO/RTO나 첫 배포판 전체 수용이 아니다.

## 구현 계약

`scripts/verify_pilot_worker_recovery.py`는 기존 공급 guard·설치 이력·단일 writer lock·내구 `_intent`·정확한 UID/RV DeleteOptions·native Ready/controller/image 검사를 재사용한다. 별도 권위·회계·중앙 상태 저장소·SQL·console entrypoint·image/wheel을 추가하지 않는다. 설치별 Client/인증/tunnel 어댑터가 필요한 source 검증 함수이며, 문서만으로 전체 사용자 여정을 자동화한 공식 CLI라고 표시하지 않는다.

대상은 기존 runtime Deployment map의 API를 제외한 worker3개뿐이다. API/DB/foreign 이름은 현재 guard·효과 전에 거절한다. 각각의 `original` spec/Deployment UID·현재 주체/대상/Secret/완료 공급 head를 확인하고 native Ready/ReplicaSet/Pod/image를 읽는다. 현재 delete 권한→원래 Pod UID/RV를 포함한 intent fsync→효과 직전 guard/같은 UID/RV/기한 재검사→DELETE **한 번**이다. Deployment spec/replica·Secret·RBAC·host·GPU·Unknown은 바꾸지 않는다. 새 Ready Pod는 같은 Deployment/ReplicaSet/image여야 한다.

기존 intent가 있으면 새 DELETE는 거절한다. `observe=True`는 같은 private 디렉터리의 원래 contract/plan/worker/UID/image/DeleteOptions/path를 대조하고 현재 guard/Ready만 읽는다. 응답 유실·관찰 기한·프로세스 종료 뒤에도 원래 Pod가 남아 있다는 이유로 재DELETE하지 않는다. 기한 종료는 `ObservationExpiredNotTerminal`이며 물리 반환이나 terminal 증거가 아니다. intent가 저장됐지만 효과가 없었던 경우도 읽기만 한다. private intent는 운영 기록이지 서명된 물리 권위가 아니다.

새 replacement Pod는 기존 깨끗한 Ready 조건을 만족했다. 누적 restartCount를 느슨하게 하는 새 정책이나 임의 안정 구간은 도입하지 않았다. Pod 교체만으로 모든 중복 실행 가능성이 사라졌다고 주장하지 않으며 명령 lease/CAS/회계는 기존 중앙 경로가 책임진다.

## 실제 pilot 결과와 영향

기존 cluster-owner subject·cluster/namespace/node UID/boot·원래 공급 plan20b36550/head2c701b90·Secret·Ready4·각 Pod delete 권한을 대조했다. 기존 verify-full TLS READ ONLY로 금융18테이블/원장/Credit과 worker 명령을 먼저 확인했다. outbox0, serving command Done2, scope command Done3/Failed2였으며 Ready/Claimed/Issued는0이었다. 이 시점 idle 조건에서만 진행했다.

같은 `gpu-platform-pilot-release-v0580`/workstation1의 세 역할을 순차로 교체했다. 각 효과 뒤 같은 intent의 읽기 전용 조정도 수용했다.

| 역할 | 이전 Pod UID | 새 Ready Pod UID |
| --- | --- | --- |
| 일반 worker | 3bf95ca1-2a4c-418b-b253-64d73e94736a | 1275e504-39ab-4fc7-bcc9-c46d07a8d6e5 |
| user-serving-worker | 4838cb3c-dfca-489f-895c-d975e011142a | f81fc94f-83c9-4635-b54c-c38e44ac0393 |
| serving-scope-worker | 6ae3e099-817b-4764-abe2-183abdb46897 | 7a2c8d16-5e18-4fbe-8e48-af9a67f76ff2 |

원래 Deployment/ReplicaSet/image·spec은 유지됐고 API Pod b6a74479는 교체하지 않았다. 별도 목록 조회에서 old UID3 부재와 Ready4를 확인했다. 공급 head/이전 Secret/공유 Secret·reader5 exact RBAC·Service/정책6 UID/spec·원래 DB Pod/container/restart/PVC를 보존했다. 이후 같은 TLS READ ONLY 비교에서도 금융/예약/quota18테이블·원장/Credit/잔액은 원래062 백업과 같고 명령3종의 상태 수는 위와 같았다. 이 상태 수 비교를 명령 원문 전체 hash 동일이나 처리 중 재실행 수용으로 확대하지 않는다.

임시 Pod/정책/Secret/권한 생성0·TokenRequest/키/epoch 회전0·새 dump/수동 SQL0·보존35DB 접촉0이다. 새 worker3은 현재 제품이므로 정리 대상이 아니며 보존했다. 소유한 전후 READ ONLY SSH transport는 종료했다. 과거 LWS ApiAbsent·예약 미해제/Unknown은 유지한다. native reader token은 이전에 만료됐고, 이번 worker 복구는 새 reader 활성화·실제 LWS 요약 성공이 아니다.

## 시험·실패·검증 기록

최신6파일 **322수집/322 call/322통과**(신규23/기존299)·966phase·JUnit78.665초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3995 전후 동일·새 `/tmp/g111t.vrXd49au` fixture pidfile0·전체 프로젝트 수집/실행0이다. 최종 source가 고정된 뒤 실행했으며 제품 package/SQL/lock/image/wheel 변경0이다.

신규23은 target3/API·DB·foreign 거절, UID/RV·현재 guard/권한·응답 유실·timeout·controller drift·변조·8경쟁 한 DELETE·intent 저장 실패·미발행 intent의 읽기 전용 만료를 검사한다. 실제 child가 합성 DELETE 효과 직후 exit73한 뒤 새 process가 같은 intent를 **재DELETE 없이** 읽는 사례도 있다. 별도 실제 worker child는 새 `/tmp` DB의 명시 fake runtime 효과 commit 후 exit73하며, 실제 1초 명령 lease 만료 뒤 다른 process가 같은 명령을 claim해 effect_count1/lease_epoch2/Done을 수용했다. 이 lease 만료는 command delivery 회수이며 Unknown 예약/Credit 해제가 아니다. LOCAL DB/fake runtime·합성 native와 실제 pilot idle Pod 교체를 구분한다.

후보20·이전 source321은 합산하지 않는다. 첫 최종 호출은 존재하지 않는 TEST 파일명으로 수집 전 exit4였다. 실제 읽기 전용 preflight는 잘못 적은 worker 이름으로 효과 전에 실패했다. 임의 alias 대신 기존 runtime map을 재사용하고 정확한3이름 재현 시험을 추가한 최종322를 다시 실행했다. 첫 Ruff/타입 주석 보정도 실제 클러스터 실패/수용과 구분한다.

감사 `/tmp/gp-worker-recovery.pCdQCleI/audit-result.json` SHA `6fba7b0b816c84c042b25e1c36d3a7afb0311ef341d816f4d2b5c6f2706e3e8b`,165참조다. 직전646·도구161·원래 서명/공급 이력·SQL001..064/uv.lock/원본11/동결45를 보존했다.

최종 대조는 구현/시험 파일이 위 최신 소스와 같고 감사165참조의 크기/해시가 유지됨을 확인했다. 변경2파일 Ruff/format·source mypy·원본11/설계 링크·OpenAPI check·diff check의6종도 통과했다. 전체 프로젝트 회귀 실행을 대신하지 않는다.

## 다음 필수 개발·시험

완료한 client-go/CA·주소·UID·동일 MAC/API 재시작·이번 idle worker 교체를 반복하지 않는다. P1 원래 적격 물리 복구 또는 구체 공유 위험 분리→실제 source-S1/원문/headACK/current·독립 allocation/end/fence/FD-VMA·동일 LWS/GPU 비영 중앙 정산·지원 다중노드와 P2 live 요약/전체 사용자 여정은 남는다.

P3는 실제 수용할 지원 규모/시간/노드/이미지/저장소 고정·그 범위의 동시/in-flight 및 DB/worker 장애·민감 backup/restore·외부 source/key/epoch 회수/custody/RPO-RTO·최종 안정 전체 회귀/runbook/RC가 남는다. 이번 idle 교체/로컬 child 시험을 그 전체 수용으로 대체하지 않는다. **첫 배포판 미완료**다.
