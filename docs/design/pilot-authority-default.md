# P1-O3/R2-A·P2 — pilot 중앙 증거 검증기의 안전 기본값

2026-10-22 / 기준 `44fef6b` / 개발 v0.829 후속 / schema062.
[현재 상태](status.md) · [검증](../evidence/pilot-authority-default-2026-10-22.json).

## 실제 원래 실행과 로컬 결함의 구분

같은 issuer/사용자·loopback TLS GET16으로 원래 group `ccb70706-7b36-4c0e-a22f-82bac690c263`를
읽었다. group은 ApiAbsent·원래 LWS UID 보유/event9이며 meter publisher0·latest usage 없음,
observation link0·settlement0이었다. 배포 ExecutionUnknown revision6/held180µC·charged0·차단과
만료 Ready5·quota6범위2/2는 유지됐다. credit 시각은 `2026-10-21T21:13:56.066581Z`다.
group 전후 값은 같지만 여러 endpoint GET은 원자 스냅샷이나 admission/반환 권위가 아니다.
이0값은 해당 group의 중앙 연결 범위이며 모든 노드의 원문 부재를 증명하지 않는다.

현재 `ServingMetering.snapshot`은 원래 명령의 확정, 두 rank의 종료 사용 보고·관측 graph·독립 source를
요구한다. `recover-object`는 원래 UID의 취소 정리만 수행하며 사용/물리 반환을 복원하지 않는다.
따라서 이 자료만으로 정산 재시도나 현재 source 등록을 과거 복구로 보고하지 않는다.

별도 실제 readonly에서 원래 API Pod UID·Secret UID·mount의 config SHA 일치를 확인했다.
현재 image829는 이미 `serving_authority=postgres-current-head-v1`을 명시한다. 아래 누락 결함이
현재 pilot의 차단 원인이라거나 실제 잘못된 보고가 수용됐다는 주장은 없다. raw Secret/자격·전체 사용자
manifest/argv·관측 원문은 출력·저장하지 않았다. 실제 cluster/DB35/Unknown 변경은 없다.

## 재현과 최소 보정

이전 private loader는 authority 누락/null을 허용했고 `build`는 그대로 `(None,None)` adapter를
조립했다. 그 결과 pilot 설정 실수로 기존 중앙 current-head 검증을 비활성화할 수 있었다.
새 /tmp PostgreSQL·합성 Kubernetes/인증 metadata에서 원래 실행을 정리한 뒤 새 TEST publisher의
서명 보고를 제출해 누락/null 모두200을 받는 실패2를 재현했다. 이는 실제 GPU 권위 시험이 아니다.

생산 변경은 기존 서버 entrypoint 두 곳뿐이다.

- `deployment_config.serving_authority_contract`: pilot의 누락/null은 기존
  `postgres-current-head-v1`로 정규화한다. 새 profile/provider나 설정 opt-in을 추가하지 않는다.
- private `load`와 `main.build`가 같은 순수 선택기를 사용한다. `build`는 issuer/DB 생성 전에 선택을
  검사한다. 미지원 타입/값을 실패 fallback이나 DB pool 생성 뒤의 오류로 처리하지 않는다.
- 명시 local profile의 누락/null fixture 동작은 그대로다. 명시된 기존 provider도 그대로다.
- 기존 Postgres usage/release provider·같은 UoW의 current 등록/epoch/head·독립 증거·현재 권한/CAS·
  불변 이력·원자 회계/감사·심사와 idempotency를 재사용한다. API/SQL/회계기·물리 가드 변경0이다.

최종 누락/null 시험은 같은/다른 key의 보고를 `ServingUsageCandidateIneligible`로 거절하고 전체 table
계수·hold/예약/quota를 보존한다. 모든 loader process·local 호환·미지원 값의 외부 구성 전 거절과
기존 중앙 정산의 긍정/실패·경쟁/재시작·권한 철회·감사 원자성도 회귀했다.

## 시험·offline 설치물·보존

최종 고정 source2107에서 **12파일210 수집·실행·통과(신규46/기존164),630 phase·335.55초·
실패/오류/skip0·경고2·원래 pytest/driver exit0**다. literal ID/JUnit/all phases/원래 PID 종료와
전후 source를 대조했다. 첫 TEST 비UTC 입력 거절4·정상 UTC의 생산 수정 전200 실패2·첫 후보
160통과/fixture Unix socket107byte 경로 실패1은 별도다. 후보와 최종 제품/TEST source는 같으며
최종은 짧은 새 /tmp 경로를 사용했다. 원래 작업을 강제 종료하지 않았다. 정적/OpenAPI5 exit0,
전체 프로젝트 수집/실행0·이전 통과/CLI 호출 합산0이다.

서버 wheel1만 offline 재빌드하고 원래 wheel6개의 SHA를 보존해 전체7/payload867의 RECORD·metadata·
dependency/console27 선언을 현재 source와 대조했다. 기존 공식 설치 검증기로 새 로컬 환경에
wheel7/dependency31을 설치해 CLI27을 실행했다. 네트워크 download·개발 dependency bridge·실제 cluster/
managed DB 접촉·native/image build·host 설치/rollout·RC 수용은 없다. agent/native source와 기존 node
prefix를 바꾸거나 새 서버 wheel을 그 prefix에 덮어쓰지 않았다. 실제 API/worker는 image829다.

생산2/신규TEST1 외2104 source·SQL001..062/uv.lock/원본11/동결45·직전310 봉인을 보존했다.
새 PG pidfile0이며 감사114자료 SHA는
`cd1b518d2581feafa3e07a7b92e25f3dab3593fb8bc423fa0ef6bee11e5e1c43`,
최종 source manifest SHA는 `3d53a9a9565110f7b58c6591b6da0026161aebfce80d53e79151bd66f131928c`다.

## 미완료 조건과 다음 개발·시험

이 보정은 Unknown의 해제·과거 사용/반환 소급 증명이 아니다. 서버 보정의 실제 설치 반영도 남는다.
원래 적격 driver/end/fence·전체 FD-VMA/위임 수명을 통한 중앙 복구 또는 구체 공유 물리 위험 분리와
현재 scope가 필요하다. 단순 source/프로젝트/tenant 변경으로 공유 예산과 물리 위험을 우회하지 않는다.

이후 하나의 원래 live frame에서 signed Begin/Ready→실제 member Create/Start→동일 recorder
source-S1/Raw/archive/headACK·응답 유실/재전송/재시작→같은 사용자 GPU/LWS 비영 중앙 정산·지원 다중노드→
동일 설치P2 공식 사용자/복구→고정P3/RC·RPO/RTO·최종 안정 source 전수를 수용한다. 완료한 node 준비/
OS/ALL·같은 승인·닫힌 owner 시험을 반복하지 않으며 첫 팀 배포판은 미완료다.

## 후속 offline 이미지와 양 노드 보존 journal 확인

2026-10-22 / 기준 `5947e17` / 생산·TEST 소스 변경0.
[후속 검증](../evidence/pilot-authority-image-2026-10-22.json).

이전 group GET의 연결 공백과 노드 전체 원문 부재를 구분하기 위해 같은 승인 범위에서 현재
주체·cluster/namespace/node/helper UID·boot·exec 권한을 확인했다. 기존 helper의 read-only host mount로
`/var/lib/gpu-platform` 아래 최대 깊이7의 보존 경로를 읽었다. 링크는 따라가지 않았고 Python/설치
payload·이미지/rootfs·CNI/native·uv-cache 등 명시 목록은 제외했다. 최종 탐색의 한계 도달/읽기 실패는0이다.
workstation1은752디렉터리/1786파일 중 journal79/242행, Spark는634/1283 중29/40행이었다.
SQLite는 mode=ro/query_only/trusted_schema=OFF·DELETE journal·sidecar 부재·전후 pin/bytes/SHA를
대조하고 알려진 scope/identity/records/events/snapshots/acks/quarantine/facts/batches/archive_witnesses만
조회했다. 두 순차 조회의108 SHA도 일치했다. 최종 미검사 테이블0이며 raw/자격 값은 출력·보존하지 않았다.

원래 attempt/group/workload/deployment/LWS의5 UUID가 알려진 원문·envelope·scope·receipt 열에서
발견되지 않았다. 이는 진단 검색이지 모든 JSON 의미/서명의 검증, 제외 경로·외부 archive 부재나
NeverAllocated/driver/end/fence/반환 권위가 아니다. 재전송/새 source/과거 서명·host/GPU/PG/제품 변경0이다.
이번에 group/Credit GET을 다시 수행하지 않았으므로 이전 GET 시각의 상태를 새로운 조회로 부르지 않는다.
초기 도구 이름과 표준 inspect 모듈 충돌, 상세 stderr를 보존하지 못한 최초 원격 exit1,
후속 캐시 탐색 한계와 legacy archive 테이블의 초기 거절을 구분했다. 최초 원격 실패의 유일 원인은
확정하지 않았으며, 최초 불완전 탐색의0을 부재 근거로 쓰지 않았다.

직전 검증 wheel7을 재빌드하지 않고 기존 검토 base config ID를 확인해 공식 Containerfile로
network=none/pull=false 이미지를 빌드했다. 현재 source2107·설치payload867은 그대로이며
`gpu-platform-pilot-runtime:local-v0829-authority-5947e17`의 config ID는
`sha256:bce96d73715dc9245fcb7f03271fd5434bd744cddae643bd1af3066c039f03ed`다.
이는 registry digest/실제 rollout/RC가 아니다. 공식 이미지 검증기는 nonroot10001·read-only rootfs·
cap-drop ALL/NoNewPrivs·host mount0·network none에서 전체 payload/dependency31·CLI27·pip check를
통과했다. 설치된 selector의 pilot 누락/명시값·local null·미지원값 거절과 중요 모듈을 확인했고
이전 image35를 보존했다. tar314394624bytes/gzip131966589bytes를 내보내 SHA·config·태그·gzip 원문을 대조했다.

같은 고정 source의 이미지·offline 설치·CAS rollout 관련4파일은350 수집/실제 call350/통과350·
1050 phase·20.87초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. literal collection/모든 phase/
JUnit/source 전후 일치·새 PG pidfile0을 확인했다. 최초 runner의 미생성 부모 경로는 수집350 중
call35통과/315setup오류·exit1이며 같은 소스의 새 mktemp 부모 경로에서 정정했다. 두 cohort를 합산하지
않는다. 전체 프로젝트 수집/실행0이고 native/capsule/클러스터 반입·rollout/S1/GPU/정산0이다.
Dockerfile의 기존 InvalidDefaultArgInFrom 경고1은 보존했으며 실제 명시 base ID/레이어 검사는 통과했다.

보호 자료·이전114봉인·현재 source2107을 보존한 후속 감사207의 SHA는
`8f49cc5955289fe0111e8c2106fb5c4c6976f44c4b624c44a605a71964b07b5f`다.
다음 독립 작업은 기존 승인 TLS/import/CPU smoke와 공식 Secret/four-Deployment CAS rollout·
같은 설치의 실제 역할/check/API/CLI/worker 및 기존 Unknown 보존이다. 과거 실행 복구를 공급의
선행조건으로 추가하지 않는다. P1 실제 admission은 여전히 적격 원래 복구 또는 구체 공유 물리 위험 분리가
필요하며 이를 새 source/project로 우회하지 않는다. 구체 새 자료/상태 변화 없이 같은 journal 탐색·완료
설치 준비·OS/ALL·승인을 반복하지 않는다. P1 실제 source-S1/GPU/비영 정산/다중노드→동일P2 사용자/복구→
고정P3/RC·최종 안정 source 전수는 미완료다.

## 후속 실제 반입과 공식 CAS 배포 수용

2026-10-22 / 기준 `3ae23d6` / 실제 제품 소스 `5947e17` / schema062.
[검증](../evidence/pilot-authority-rollout-2026-10-22.json).

기존 승인 대상 workstation1/원래 boot·system/trial/product namespace와 현재 주체/접근을 확인했다.
새 권한/host/노드/GPU 설정 변경 없이 기존 `materialize_nri_s1_pilot_credentials`·TLS 전송·secure-import
공식 함수를 재사용했다. 전송/점검 자격은 승인된 private 디렉터리0700/파일0600에만 보관했고
authority source의 key/epoch는 회전하지 않았다. 제품 Secret/DSN 원문·기존 issuer key는 메모리에서만
다뤘으며 출력·커밋하지 않았다. 실제 신원/권한의 검사는 API404나 Pod 종료에서 권위를 추정하지 않는다.

정확 gzip131966589bytes/SHA·ACK·원래 서버 자연 종료0와 동일 importer Pod의 Succeeded/exit0를 확인했다.
공식 검사에서 containerd의 ref/platform content·OCI index manifest
`sha256:bb91f774f9f76b181f0732539bf6587ae674922e5d98bbdce66e7fc2ef950d1d`를 확인했다.
image config ID `sha256:bce96d73715dc9245fcb7f03271fd5434bd744cddae643bd1af3066c039f03ed`와
manifest digest는 구분한다. 원래 no-hostPath CPU smoke도 같은 image ID/marker/exit0로 수용됐다.
node GPU/native/source-S1 실행이나 물리 반환 검증은 아니다. 새 native/capsule/image 재빌드0이다.

기존 `update_release_pilot_runtime.run`의 server dry-run5에서 지속 변경0·전후 fingerprint 일치를
확인한 뒤 Secret1/제품 Deployment4를 원래 UID/RV로 CAS replace5했다. 공식 receipt
`2eda5401d4d7fee0505995821a11fffedf2b74cf5435f9eeb0b5b403ea2163f5`는 Ready4/컨테이너7/restart0다.
기존 Deployment UID·Secret UID·DB/route 등 비release 값은 같고 새 Pod UID로 정상 교체됐다.
새 설치나 새 tenant/source가 아니며 원래 OIDC Deployment UID/spec/generation/Ready도 보존했다.
현재 pilot reference는 `gpu-platform-pilot-runtime:local-v0829-authority-5947e17`이다.

새 실제 runtime4개에서 설치된 module·config/release/CA/own DSN SHA를 대조하고 own DSN만 읽을 수
있으며 다른4 DSN이 없고 mode0600임을 확인했다. 설치된 pilot selector 기본값·각자 role의 TLS
verify-full DB 메타데이터/schema062 검사도 통과했다. 별도 create-only 관리 check Job은
설치된 `gpu-platform-server check`를 실행해5역할/schema062/같은 release manifest를 반환했고
원래 Job/Pod exit0를 확인했다. migrate/DB-owner bootstrap·SQL 보정/권한 변경·개인 제품 overlay0이다.

같은 issuer/기존 사용자·운영자의 실제 GET16+16에서 `as_of`만 제외하면 scope/policy/quota와
ExecutionUnknown6·held180µC/charged0/exposure blocked가 동일했다. 같은 group UID/LWS UID와
event9·publisher0/사용 보고 없음·observation link0·settlement0도 같았다. Credit 조회 시각은
전 `2026-10-21T21:44:18.419683Z`, 후 `2026-10-21T21:48:20.629079Z`다. 다중 endpoint GET은
원자 snapshot·신규 admission/복구/물리 반환 권위가 아니다. 사용자 GPU 실행·비영 정산 시험0이다.

임시 import4/CPU smoke1/관리 Job·Pod2의 원래 UID7개를 기존 lifecycle/installer·UID/RV 조건부
삭제로 정리했다. 별도 읽기 전용 점검에서7개 부재·제품4개 예상 spec/image/Pod UID/restart0·
OIDC·비release Secret 불변과 원래 서버/터널 종료를 확인했다. 삭제한 것은 이번 임시 API 객체이며
이력/계획을 private 경로에 보존해 필요 시 새 UID의 정상 설치를 할 수 있다. 새 image·원문·기존
pilot/DB/PVC/source는 삭제하지 않았다. API 부재는 이 임시 객체 정리 증거일 뿐 GPU 반환 증거가 아니다.

첫 OIDC 이름 추정 조회는 쓰기 전에 실패했다. 실제 목록으로 수정했고 원래 importer Running 중
이른 검증과 smoke 비동기 삭제의 부재 기록 전 이른 receipt 거절을 보존했다. 같은 원래 handle/UID에서
뒤의 실제 terminal/부재를 관찰했으며 재생성·전송 재시작·Unknown 해제로 처리하지 않았다.

이번 pytest 수집/실행/통과0·전체0이다. 같은 제품 소스의 직전350·1050phase/exit0를 재실행하거나
새 통과에 합산하지 않았다. 생산/TEST/SQL 변경0·제품payload867 불변이며 root README의 오래된
현재 표기만 source 인덱스2107 중 문서1개로 정정했다. 다른2106/SQL001..062/uv.lock/원본11/동결45·
직전207 봉인/DB35를 보존했다. 실제 자료435 감사 SHA는
`4d6f8961d371422e1b776abd8d1bcb182caacef4b8f77eafbf9476934eec66f3`다.

다음 독립 검증은 같은 설치의 기존 공식 CAS rollback→재적용 및 worker 재시작에서 역할/설정·
Unknown/원장/Credit 보존이다. 실제 P1 원래 적격 복구 또는 구체 공유 물리 위험 분리·현재 scope,
동일 원래 live frame의 source-S1/Raw/archive/headACK·유실/재시작·실제 사용자 GPU/비영 정산·
지원 다중노드, 동일P2 공식 사용자/복구와 고정P3 동시·장애·backup/RPO-RTO·최종 안정 source 전수는
여전히 미완료다. 완료 공급/키/layout/CNI/OS/ALL·같은 승인·구체 새 자료 없는 journal 탐색을 반복하지 않는다.

## 후속 실제 rollback과 worker Pod 교체 보존

2026-10-22 / 기준 `f5c1419` / 최종 실제 image source `5947e17` / schema062.
[검증](../evidence/pilot-rollback-restart-2026-10-22.json).

같은 승인 pilot의 현재 주체·namespace/node UID/boot·권한과 명시 중앙 provider를 다시 확인했다.
기존 이전/current image의 containerd ref/content와 원래 manifest digest를 확인했고 새 빌드/반입은 없다.
공식 `update_release_pilot_runtime`의 server dry-run5→CAS5로 이전 schema062 이미지에 rollback하고
같은 방식5→5로 현재 authority image를 재적용했다. 각 단계 Ready4·Secret/Deployment UID·비release
자격·OIDC UID/spec/generation은 보존됐다. 이후 같은 요청을 replay했으며 private runner가 replace를
금지한 상태에서 Ready4/지속 쓰기0으로 수용됐다. 실제 응답 유실을 주입한 시험은 아니다.

진행 명령0을 관측한 상태에서 일반·user-serving·scope control-worker Pod3개를 한 개씩
원래 UID/RV 조건부로 삭제했다. host/PID/GPU 자원이 없는 control Pod만 대상으로 했고 요청은 각각1회다.
같은 Deployment/ReplicaSet의 새 Pod UID/Ready와 원래 API UID 불변·spec/비release 설정 불변을 확인했다.
소요32.345845/33.179404/31.646224초는 이 제어된 시나리오의 관측치이며 RTO/SLA가 아니다.
Pod API 부재는 논리 교체 확인이지 GPU 반환/fence 또는 원래 OS 프로세스 custody의 증명이 아니다.
실행 중 명령/동시 workload의 crash 복구를 이 결과로 수용하지 않는다.

baseline/rollback/reapply/restart의 네 관리 Job에서 설치된 기존 `restore_database_audit._audit`를
READ ONLY 진단에 재사용했다. 실제 pilot endpoint/verify-full을 고정했고 REPEATABLE READ READ ONLY,
UTC·statement/lock timeout·schema 검사·기존 원장/Credit 재계산을 유지했다. raw row·Secret·DSN은
내보내지 않고 **143table/6sequence=149지문**을 저장했다. 네 state hash는 모두
`d96f7b7de5b9d5357917a59f4e659aba205f6f61b2740e7b3194ab67ab7bd171`이었다.
원장/Credit 재계산도 같지만 closed interval/ledger segment는0이며 실제 비영 정산의 증거는 아니다.
모듈의 복구용 quarantine/activation metadata는 제거·비권위 진단으로 표시했으며 live DB 격리·복원은 없다.

rollback/reapply/restart의 runtime4개씩12개 역할 검사에서 own DSN0600/다른4 DSN 부재·TLS role/schema062를
확인했다. rollback에는 이전 이미지에 없는 새 selector 함수를 요구하지 않으며 실제 명시 중앙 provider는
유지했다. 같은 기존 주체의 GET16×4=64에서 `as_of` 외 scope/policy/quota·Unknown6/held180µC/charged0/
차단·원래 group/event9·사용/관측/정산 공백을 보존했다. 여러 endpoint GET 자체는 원자 snapshot이 아니다.

private 감사 Job 어댑터에서 생성·관찰은 full release pin을 확인하고 정리는 현재 주체/namespace/boot,
원래 Job/Pod UID·Secret UID/비release pin으로 분리했다. release만 바뀌어도 정리는 가능하지만 외국 UID나
비release drift는 거절하는 LOCAL6개를 실행했다. 제품 코드/TEST 변경이나 새 권위가 아니다. 네 Job/Pod
8UID를 조건부 정리하고 독립 GET의 부재·최종 Ready4/역할·현재 image를 확인했다. 교체된 원래 worker3
API UID도 부재이며 이미지/이력/원문/DB/PVC/source는 삭제하지 않았다. 계획/이력을 private 경로에 보존했다.

운영자는 이미지마다 기존 공식 CLI `scripts/update_release_pilot_runtime.py`에 현재 주체/namespace/node
UID/boot·Secret/Deployment4 UID·현재/목표 image 및 manifest를 명시하고 `--dry-run` 뒤
`--apply --receipt-output`으로 실행한다. 재호출은 새 receipt 목적지를 쓰고 이미 desired 상태이면 쓰기0인지
확인한다. worker 교체는 현재 Deployment/ReplicaSet ownership을 확인한 Pod의 UID/RV DELETE 한 요청 뒤
같은 원래 요청/새 Ready를 관찰한다. timeout만으로 새 요청/Pod/환경을 만들거나 과거 Unknown을 해제하지 않는다.

이번 제품 pytest 수집/실행/통과0·전체0이며 LOCAL private 보조조건6과 실제 역할12/API64를 pytest에
합산하지 않는다. 생산/TEST/SQL 변경0·제품867 불변, source2107 중 root README 문서1 외2106·SQL62/
uv.lock/원본11/동결45·직전435 봉인 보존이다. 실제 자료1317 감사 SHA는
`9ddbe94a92ee915fcc1a595ed38c1b7fef2beee56e393d3f1b4781d6fa3a9e19`다.
다음은 동일 managed DB의 민감 backup/private 목적지 대조와 새 /tmp PG 격리 restore·원장/Credit/
Unknown/외부 source·격리/RPO-RTO다. P1 적격 원래 복구 또는 구체 공유 물리 위험 분리·현재 scope,
실제 source-S1/GPU/비영 정산/다중노드, 동일P2 공식 사용자/자격/복구와 고정P3 동시/in-flight 장애/
최종 안정 source 전수는 남는다. 완료 rollback/공급/OS/ALL·같은 승인을 반복하지 않으며 첫 배포판은 미완료다.

## 후속 기존 승인 백업의 실제 데이터 격리 복원

기준 commit273a190·현재 제품 image는 authority-5947e17/schema062다. 현재 subject/cluster/namespace/node UID·boot와 PG Pod/container/PVC, 기존 Secret 비release/OIDC·Ready4를 확인했다. 기존 승인 범위의 source/수신 개발 호스트/용도는 유지하되 과거 dump를 덮어쓰지 않으려고 새 private 경로를 선택했다. 자동 보안 검토가 이 새 민감 목적지의 명시 승인을 요구해 현재 dump 명령을 실행 전 거절했다. 이는 Kubernetes RBAC 부족이나 제품 기능 실패가 아니다. 새 dump0/파일 없음·간접 우회0이며 기존 승인 archive의 복원은 별도 진행했다. 새 경로에 대한 질문과 제품 개발·로컬 검증을 분리한다.

### 실제로 실행한 범위

1. 기존 승인 /tmp/gp625.27xsvzI5/maintenance-database.dump의 소유자·정규 파일·mode0600/부모0700·PGDMP header·719449bytes/SHA를 고정하고 원본은 보존했다. --list의 선택 TOC는1291개다. archive의 pg_dump/source는16.14이고 복원 도구는16.2다. 이번 구체 archive의 성공이지 임의 버전 조합 보장은 아니다.
2. 기존 LocalPostgres를 **명시 새 /tmp/gp-restore.YT03dG7A**에만 사용했다. 첫 sandbox Unix socket bind는 Operation not permitted/driver exit1·서버 shutdown/pidfile 부재였고 원본 DB 접촉0이다. 이 정확한 새 fixture의 Unix-only 실행을 허용한 뒤 기존 initdb 데이터를 이어 사용했다. 보존35DB 기본 CLI·기존 운영 DB·다른 PG는 시작/접속/신호하지 않았다.
3. 빈 drill DB에 --exit-on-error --single-transaction --no-owner --no-privileges로 복원했다. pg_restore 원래 exit0·2.341771837323904초, 복원+최초 진단 2.67903102748096초다. 파일/소켓 부모0700·listen_addresses 빈 값·원래 LOGIN role 없음·원본 role/자격/owner/ACL 재생성0·API/worker/issuer 기동0이다. 원래 권한/ACL 복구 동등성은 이번 수용 대상이 아니다.
4. 기존 restore_database_audit._audit의 schema062/checksum 검증·REPEATABLE READ READ ONLY/UTC·143table+6sequence 지문·기존 중앙 원장/Credit 재계산을 재사용했다. 원문 행/자격은 출력/커밋하지 않았다. 계획 stop→start 뒤149지문/전체 state hash가 같았다. 16byte header-only 손상 파생 파일은 --list가 DB 접속 없이 거절했고 그 뒤 복원 상태도 같았다. 이는 archive body의 모든 손상 형태를 시험한 주장이 아니다.
5. 자기 fixture만 원래 PID/birth로 정상 종료하고 private 데이터를 보존했다. 로컬 정상 복원 DB에 남은 Unknown hold1/Unknown execution2·원래 차단은 풀지 않았다. closed usage interval/ledger segment0이므로 비영 정산/실제 GPU 시험은0이다. 기존 감사가 반환하는 복구용 메타데이터를 live DB quarantine/실행 권위로 사용하지 않았다.
6. 실제 source의 설치된 기존 감사 Job2개는 READ ONLY snapshot만 취했다. 전후149지문/전체 hash d96f7b7de5b9d5357917a59f4e659aba205f6f61b2740e7b3194ab67ab7bd171·원장/Credit/Unknown이 같고 직전 수용 snapshot과도 같다. PG Pod/container/PVC·제품Ready4/원래 Pod·Secret 비release/OIDC가 그대로였다. 임시 원래 Job/Pod UID4개를 조건부 정리하고 독립 API 부재를 확인했다. 이 API 부재는 물리 반환 증거가 아니다.

### 현재성·권한·복구 수용의 구분

복원 상태 hash는92ed1f67d405a717de3e44655a63ef55b1694d42e0e7a2e1a6503e89b55575ab다. 기존 archive와 현재 source 사이에는 control.allocation_authority_registrations, control.allocation_authority_sources, control.audit, control.idempotency, control.release_authority_registrations, control.release_authority_sources의6개 지문 차이가 있다. 나머지143지문과 원장/Credit/Unknown 진단은 같지만 전체 상태는 다르다. archive 해시는 이번 최초 확인 이후의 불변성이며 dump 당시 source snapshot/시각/WAL의 독립 증거가 아니다. 오래된 백업을 현재 전체 복원 일치·RPO 수용으로 바꾸지 않는다.

DB custom dump만으로 외부 node raw/archive/spool·서명 키/epoch·cursor/TLS/OIDC custody·철회/재발급/제한 자격 복구를 증명할 수 없다. 합성 외부 anchor를 생성해 실제 custody를 채우지 않았고 제품 restore activation0이다. 위 로컬 소요시간은 서비스 RTO/SLA가 아니며 provider WAL/LSN/PITR·RPO/RTO 수용0이다.

### 실제 시험·기록과 다음 티켓

기존 복구 관련5파일56개를 새 /tmp TEST fixture만으로 수집/실행/통과했다(168 phase/167.481초·실패/오류/skip0·경고2·원래 pytest/driver exit0). source2107 전후·원래 PID/birth·수집/JUnit/phase/terminal을 대조했다. 이 TEST의 합성 populated graph·tamper/원자 출력/동시 생성·중단/재시작은 실제 사용자 source/GPU/nonzero settlement 권위가 아니다. 전체 프로젝트 수집/실행0·이전350/210 합산0이다. 생산/TEST/SQL 변경0·제품867·SQL001..062/uv.lock/원본11/동결45·직전1317 참조 봉인 보존이다. private /tmp/gp-pilot-backup.DvNr1xk7의 감사122참조와 명시 외부 private3참조를 대조했으며 원문/자격 출력·커밋0이다. [공개 검증](../evidence/pilot-existing-backup-restore-2026-10-22.json).

다음 독립 P3는 새 민감 목적지 명시 승인 후 같은 source UID의 최신 READ ONLY dump→별도 새 /tmp restore→동일 시점149지문·원장/Credit/Unknown 대조와 실제 외부 custody다. 기존 archive 복원·rollback/공급/idle worker·OS/ALL/동일 승인을 반복하지 않는다. P1-O3/R2-A의 적격 원래 복구 또는 구체 공유 물리 위험 분리·현재 scope→원래 live source-S1/Raw/archive/headACK·유실/재시작→같은 사용자 GPU/LWS 비영 정산/지원 다중노드, 동일P2 공식 사용자/복구·고정P3 동시/in-flight 장애/최종 안정 source 전수는 남는다. 첫 배포판/RC 미완료다.
