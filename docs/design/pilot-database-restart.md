# P3 — 현재064 백업/격리 복원·DB 재시작·복구 목적 안정 관찰

2026-10-22~23 / 기준 `400c14b` / v0.829 후속 / 같은 실제 schema064·image85c34049.
[현재 상태](status.md) · [검증](../evidence/pilot-database-restart-2026-10-23.json) · [직전 idle worker 교체](pilot-worker-recovery.md).

## 실제 수용 범위

같은 pilot의 현재064 READ ONLY backup→새 `/tmp` 격리 복원/계획 재시작 일치→원래 DB Pod UID/RV DELETE **한 번**→API live200/ready503 관측→별도 새 TLS의 최종 live/ready200→현재 제품4의 **새870초 안정 관찰**을 수용했다. 첫 배포 수용 계약의 serving 상한870초를 관찰 하한으로 썼다. 실제 관찰은 **870.5506606325507초/59표본**, 표본 간격30초 이내·추가 재시작/UID/spec/image/컨테이너ID 변화0이다.

**Idle·정상 종료 유예를 사용하는 DB 재시작 시험**이다. 전원 상실·실제 처리 중 장애/비영 GPU 정산·동시 사용자·운영 RPO/RTO·전체 첫 배포판 수용이 아니다. 중단 전 HTTP 로그와 나중 최종 TLS 조회 사이의 공백도 보존하며 연속 복구시간 측정으로 쓰지 않는다. P1의 signed Close/보유 FD 부재·tenant 차단을 새 source/tenant/SQL로 우회하지 않았다.

## 현재 사본과 격리 복원

기존 승인된 같은 개발 호스트의 `/tmp/gp-pilot-backup.DvNr1xk7/current062-capture` 내부에 새 private child `current064-before-db-restart-400c14b`를 만들었다. 기존062/부분 사본은 덮지 않았다. 대상은 같은 `gpu-platform-pilot-release-v0580/postgres-0`이다. 현재 주체·cluster/namespace/node UID/boot·DB Pod/container·Secret·공급 head·제품 Ready4·현재 권한을 확인했다.

원래 DB DNS/CA의 verify-full TLS·소유 loopback SSH 전달과 기존 `capture_database_backup`/`verify_database_backup` 소스 함수를 재사용했다. 동일 REPEATABLE READ READ ONLY exported snapshot의 dump는 **1,408,199bytes**다. snapshot/dump의 source schema는 실제064이며 과거062를 현재 자료로 표시하지 않았다. 자격/원문은0700 parent/0600 파일에만 보존했고 출력·커밋하지 않았다.

새 `/tmp/gp-db-restart.iG3Qrf0C/restore-fixture` Unix-only PostgreSQL에 `pg_restore --single-transaction --exit-on-error --no-owner --no-privileges` exit0으로 복원했다. 첫 감사 어댑터의 필수 `require_populated_graph` 인자 누락은 복원 뒤 중단됐고 fixture는 종료됐다. dump를 재적용하지 않고 같은 복원본을 재개해 **전체149지문·원장/Credit/Unknown·계획 재시작 후 일치**를 확인했다. fixture는 최종 종료·private 데이터 보존이며 제품/자격/dispatch를 활성화하지 않았다.

실제 source에서도 효과 직전·DB 교체 후·870초 관찰 후 READ ONLY 전체149지문과 역할5 flags·명령 상태 수가 같은 사본과 일치했다. 명령은 outbox0·serving Done2·scope Done3/Failed2로 Ready/Claimed/Issued0이었다. 역할 flags 보존은 `--no-owner --no-privileges` 복원의 운영 LOGIN/owner/ACL 수용을 의미하지 않는다. 사용량/원장은 비어 있으므로 비영 정산 복구도 아니다. 개발 호스트 `/tmp` 보존은 독립 custody/암호화/보존·RPO/RTO 검증을 대신하지 않는다.

## 구현과 실제 장애/복구

`scripts/verify_pilot_database_restart.py`는 기존 공급 guard·history·단일 writer·내구 `_intent`·정확 UID/RV DeleteOptions를 재사용한다. 원래 StatefulSet 전체 spec/UID·DB Pod spec/controller/image·PVC UID/원래 PV Bound와 독립 검증된 backup/restore를 결속한다. 현재 권한·같은 Pod UID/RV·사본을 효과 직전에 재검사한 뒤 한 번만 DELETE한다. force/grace0·StatefulSet/replica/PVC/Secret/권한·DB DML/DDL은 변경하지 않는다. 기존 intent가 있으면 `observe=True`의 읽기 전용 조정만 가능하며 timeout/부재는 재DELETE나 물리 반환 근거가 아니다.

처음 사전 어댑터는 CA와 서버 인증서를 혼동해 intent/DELETE 전에 중단했다. 올바른 `api-ca.pem`로 대조한 별도 재개에서 원래 DB Pod `acafc568-a472-4517-9093-6ce4b9e601b5`를 교체했다. 새 UID는 **`06a7eb90-61f7-4551-914d-e369a769847e`**, 같은 StatefulSet/spec/PVC/DB image·새 container/restart0이다. API Pod b6a74479와 worker3 Pod UID는 유지됐다.

첫 관찰은 Pod별 `kube-api-access-*` 자동 볼륨 이름 차이로 중단됐다. 새 Pod는 Running이었고 같은 original intent를 보존했다. 전체 StatefulSet spec SHA를 먼저 확인하고, token expiration/path/default audience·CA·downwardAPI·readonly mount·정확한 기본 필드와 원래 template 전체를 대조하는 보정을 추가했다. 임의 볼륨/권한/이미지·audience·CA·mount 변경은 허용하지 않는다. **원래 full Pod hash를 새 값으로 rebase하지 않았으며 재DELETE0**이다. 직접 TokenRequest/권한 생성0이고 DB의 기존 자동 SA admission 정책만 유지했다.

최초 DELETE는 보정 전127 소스였다. generated-volume 보정141 소스는 같은 intent를 읽기 전용 조정했고, 최종370 소스는 현재 DB/제품·870초 구간·종료 후 보존을 검사했다. 이전 소스 시험을 최신 통과로 표시하거나 새 DELETE를 실행한 것으로 기록하지 않는다.

중단 전 HTTP63표본에는 live200·ready503 세 번이 있고, 그 뒤200은 기록되지 않았다. 별도 새 pinned CA/Host/SNI TLS GET으로 최종 live/ready200을 확인했다. “중단 전 로그에서503→200을 연속 관측했다”는 초기 판단은 철회하며 관찰 공백을 그대로 남긴다. 870초 종료 후에도 새 TLS live/ready200을 다시 확인했다.

## 최초 기동과 복구 판정 분리

시험 전후 worker3의 제품 컨테이너 restartCount가0→2로 증가했다. 현재는 모두 Ready이며 직전 로그는 각각 **exit1/`psycopg_pool.PoolTimeout`**이었다. bounded 로그 원문은 위 승인 private 목적지에만 보존했다. 최초 기동용 재시작0 비교가 이 복구를 거절했다.

`scripts/update_release_pilot_runtime.py::_ready_evidence`의 기본값은 여전히 깨끗한 최초 기동/재시작0이다. 복구 호출만 정확한 이름별 현재 restart count를 명시하고 완전한 container/init 상태·Running·Ready·init 완료·현재 Deployment/ReplicaSet/Pod/image/spec을 검사한다. count를0으로 바꾸거나 raw를 수정하지 않는다. 복구 표본은 실제 container ID와 count를 반환하며 단독으로 안정 수용이 아니다.

`stable_recovery`는 같은 process의 단조 시계로 최소870초·간격30초 이내의 새 구간을 요구한다. UID/spec/image/containerID/count 변화·미완전 상태·권한 오류·clock 역행·관측 공백은 실패다. 모든 역할의 원래 Pod/controller와 현재 권한을 재검사하고 프로세스 재시작 때 과거 구간을 이어 붙이지 않는다. 이것은 표본 기반 idle 검증이지 연속 telemetry나 GPU fence가 아니다.

초기 GET-only 관찰기에서 기록 저장 지연이 마지막 검증 표본을 대신할 수 있는 판정 결함을 발견했다. PID/birth/UID/argv를 확인한 그 observer만 SIGINT(-2)로 중단했다. 제품/DB 신호0·부분 표본 보존이다. 재현 시험과 마지막 표본 시각 판정을 보정한 뒤 **별도 새 전체 구간**을 실행했다. worker의 기존 restart2는 유지한 채 추가0이며 API/sidecar/init의 기존0도 유지됐다.

## 최신 시험·보존·다음 필수

최종7파일 **370수집/370 call/370통과**(신규53: 새 TEST50+기존 runtime TEST 확장3, 기존317)·1110phase·JUnit148.644초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. source3999 전후 동일·새 `/tmp/g112t.lyZvTogJ` fixture 종료·전체 프로젝트 수집/실행0이다. candidate23·이전127/141/369와139통과/1fixture 실패를 합산하지 않는다. 제품 package/SQL/lock/image/wheel 변경0이며 source operator2파일/TEST2파일만 변경했다.

최종 Ready4·원래 API/worker3 UID/spec/image·공급 plan/head/Secret·reader5 exact RBAC·Service/정책6·같은 StatefulSet/PVC를 확인했다. 원래 DB UID 부재는 별도 확인했으나 물리 반환 권위로 쓰지 않는다. 전후 전체149지문·역할5·명령 상태·Unknown 보존이며 소유 SSH/API 전송과 observer는 모두 종료했다. 보존35DB·host/GPU·수동 DML/DDL·Unknown/Credit/slot 해제0이다.

감사 `/tmp/gp-db-restart.iG3Qrf0C/audit-result.json` SHA `62432e283d387791e1ded86458e7ef9a796f73eaf006faefa079f5826a0ae83e`·426참조와 승인 목적지14참조다. 직전165/도구161·SQL001..064/uv.lock/원본11/동결45·역사 서명과 원래 사본을 보존했다.

최종 구현/TEST4파일은 위 고정 소스와 같으며 감사426+외부14의 크기/해시를 재대조했다. Ruff/format·source2파일 mypy·원본11/설계 링크·OpenAPI check·diff check의6종도 통과했다. 전체 프로젝트 회귀를 대신하지 않는다.

다음은 P1 원래 적격 복구/구체 공유 위험 분리→실제 source-S1/원문/headACK/current·독립 allocation/end/fence/FD-VMA·동일 LWS/GPU 비영 중앙 정산·지원 다중노드, P2 live 요약/전체 사용자 여정이다. P3 지원 범위 고정·동시/in-flight·전원/DB/worker 장애·운영 역할/ACL 및 외부 artifact/key 공동 복구·custody/RPO-RTO·최종 안정 전체 회귀/runbook/RC가 남는다. 완료한 idle 교체·이번 정상 DB 재시작/870초를 반복하지 않는다. **첫 배포판 미완료**다.
