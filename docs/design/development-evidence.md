# 로컬 개발 — 구현·검증 증거

v0.67: [전용 provider·권한·TLS](serving-provider-contract.md)를 서로 다른3개 localhost TLS origin·별도 credential과 임시 PostgreSQL에서 검증했다. 전후 SA/RBAC 회수·범위 밖 읽기 금지·pin 변경 latch·trickle 기한·Unknown/회계 불변·DB 잠금과 CLI/RBAC 검토를 포함한다. 전체 결과와 초기 TLS fixture 종료 대기/실행 중 policy 버전 불일치 기록은 [최종 JSON](../evidence/serving-provider-2026-09-19.json)에 남긴다. 실제 클러스터 변경이나 모델 측정기 수용은 아니다.

v0.66: [독립 live witness](serving-witness-contract.md)의 새 challenge·전체 UID graph·runtime rank/image/model 서명·회수 latch와 실제 임시 DB/loopback TLS 통합을 검증했다. 신규82시험과 기존 회귀·정적검사·6wheel/319자료·기존41migration/고정45파일 보존 결과는 [최종 JSON](../evidence/serving-witness-2026-09-19.json)을 따른다. 초기 TLS fixture의 namespace 요약 응답 문제는 전체 metadata fixture 경로를 추가하여 수정했으며 실패 기록은 남긴다. 실제 cluster/GPU·운영 observer/fence 수용으로 계산하지 않는다.

v0.52: [전용 agent·실제 GPU 수용](volcano-agent-live-validation.md)과 [검토 범위](volcano-agent-live-review.md)를 추가했다. 실제 SA27SSAR/4HTTP, 정상/실행 중 취소 수치·원장·Credit·UID정리 통과. 최초 미배치 실패와 inventory에 의한 시작 전 만료도 별도 보존했다. source 수정은 RBAC 이름 생성·native Job tracking finalizer·core ServiceList 타입 보충이다. 최종 관련회귀·정적검사·6wheel/261자료·고정45파일은 [실측 JSON](../evidence/volcano-agent-live-2026-09-19.json)을 따른다. 전체1,815개는 수집 수다.

v0.51: [실제 학습 CPU 시험](volcano-training-cpu-validation.md)3시나리오·6rank Job/3PodGroup·독립 최종404 재조회 통과. 관련103개 자동시험(새10개), ruff/format328파일·mypy218제품소스·새 script 타입 검사 통과. 전체1,769개는 수집만 했고 이번 전체 회귀 실행 주장은 하지 않는다. [검증 JSON](../evidence/volcano-training-cpu-2026-09-19.json). 제품 package·migration·OpenAPI·의존성 변경0.

v0.50: [Volcano 학습 제어](volcano-training-control-contract.md)와 [추가 RBAC 검토](volcano-training-rbac-review.md)를 작성하고 API/CLI·worker·quota/Credit·내구 생성/중지/정리를 연결했다. smoke profile의 로컬 검증이며 실제 gang 학습·checkpoint/report 확장은 후속이다. [검증 JSON](../evidence/volcano-training-control-2026-09-18.json).

최신 v0.49: [v0.49 NRI 관측 wire](nri-observer-protocol-contract.md) · [학습 Volcano compiler](training-volcano-compiler-contract.md) · [중앙 ACK 설계](observation-ingest-contract.md). P-01 로컬 wire·T-VOL-01 offline compiler를 구현했고 M-04는 계약을 고정했다. 실제 배포/학습 gang·중앙 ACK/정산은 미완료다. 검증은 [실행 기록](../evidence/nri-training-integration-2026-09-18.json)을 따른다.


최신 구현(v0.48): [v0.48 할당 v2·callback 구현](allocation-lifecycle-v2-contract.md) · [Volcano 학습·추론 역할/학습 후속](volcano-training-integration.md).M-01~03의 로컬 모델·callback inbox·capability 조합을 구현했다. 신규80시험과 기존 회귀 결과는 [검증 JSON](../evidence/allocation-lifecycle-v2-2026-09-18.json)을 따른다. FR-02/03/05/07/14/15/16/26/49/50/87·NFR-01/03·UR-02의 제한 구현 증거이며 운영 완료 상태를 올리지 않는다. 다음은 P-01/M-04와 독립 학습 T-VOL-01이다.


## v0.47 실제 source 조사·설계 검토

[검토서](allocation-source-review.md)와 [JSON](../evidence/allocation-source-review-2026-09-18.json)에 실제 NRI subsystem/socket·DRA 객체 부재·driver/노드 상태, pinned K8s/K3s/NRI/NVIDIA 원본과 한계를 기록했다. container ID 선행·Claim 공유·NRI 단절·full-GPU unprepare의 한계를 [v2 설계](allocation-lifecycle-v2-design.md)에 반영했다. 제품 코드는 변경하지 않았고 v0.46의1,533시험을 이번에 새로 실행한 실적으로 합산하지 않는다.

## v0.46 경계 이벤트·내구 의도/응답

[계약](boundary-journal-contract.md)과 [검증 JSON](../evidence/boundary-events-2026-09-18.json)에 Python port·3종 서명·SQLite/CLI·응답 유실·프로세스 종료·순서/공백·저장 실패 검증을 기록한다. 실제 source나 GPU를 호출하지 않은 합성 시험이며 실행/과금/반환 gate는 false다.

## v0.45 UID-bearing checkpoint·checksum

[계약](device-checkpoint-contract.md)과 [검증 JSON](../evidence/device-checkpoint-2026-09-18.json)에 Python/Go checksum·UID 대조·파일 교체 방어·CLI·실제 두 노드 결과를 기록했다. 과거 UID가 남은 파일은 유효한 checksum이어도 현재 allocation으로 인정하지 않는다. 기존 학습 수집기와 이름 충돌을 수정하고 원본 복원/별도29개 시험을 확인했다. [경계 이벤트 계약](allocation-boundary-contract.md)은 후속 source·중앙 ACK/fence 수용을 정의한다.

## v0.44 GPU 장치 관측·교차 대조

[계약](device-observer-contract.md)과 [검증 JSON](../evidence/device-observer-2026-09-18.json)에 Unix gRPC·원본 wire·GPU/CRI 교차 대조·journal/CLI·두 노드 실측을 기록했다. 네 관측은 모두 기존 helper의 재시작/할당 부재로 Unknown이다. 진단 bridge의 응답 한도 초과 종료 지연을 발견·수정하고 회귀 시험을 추가했다. 과금/반환·물리 fence·공개 serving 수용으로 계산하지 않는다.

## v0.43 노드 관측·원본 보존

[계약](node-observer-contract.md)과 [검증 JSON](../evidence/node-observer-2026-09-18.json)에 구현·전체 테스트·두 노드 실제 CRI 조회를 기록했다. 단일 세대 수용을 만족하지 않는 기존 plugin은 Unknown으로 보존했다. 최초 진단의 PATH 실패와 수정 후 실제 조회 결과를 구분하며, CRI 시각을 GPU 사용량/반환으로 계산하지 않는다. schema031/OpenAPI와 과거 DB/Unknown/Credit 이력은 유지한다.


## v0.42 — 서명 사용 증거·독립 정산 검토

[계약](serving-metering-contract.md), [검증 JSON](../evidence/serving-metering-2026-09-18.json). source별 domain 분리·현재 신원·서명·sequence/hash chain·고정 rank/Pod/container·누적 open/closed 구간을 검증해 공통 회계에 반영한다. 별도 반환 source·10분 challenge·독립 관리자 검토로 정산을 원자 완료한다. API404만으로 종료/환급을 만들지 않으며, schema030의 기존 그룹/Unknown/Credit을031로 보존한다. 실제 물리 관측과 fencing 수용은 아직 없고 합성 증거 테스트임을 유지한다. 최종 수치는 검증 JSON을 따른다.

## v0.41 — 내부 추론 GroupAttempt와 전용 전송

[계약](serving-groups-contract.md), [검증 JSON](../evidence/serving-groups-2026-09-18.json). 새 serving-lws 회계 주체와 원자 예약 전환, 별도 내구 명령·기본 실행 gate, 생성 응답 유실/lease/late ACK, UID 삭제와 제한 재시도, 구조 관측·Pod 교체 중지, API/client/CLI 조회 및 schema030을 추가했다. 외부 생성 전 Unknown을 기록하며 API404를 반환/환급으로 해석하지 않는다. 실행 완료나 실제 모델 수용을 주장하지 않는다. 최종 테스트/패키지/보존 수치는 검증 JSON을 따른다.

## v0.40 — 내부 추론 예약과 회계 경계

[계약](serving-reservations-contract.md), [검증 JSON](../evidence/serving-reservations-2026-09-18.json). 공통 quota/Credit 예약 함수를 batch와 serving이 재사용한다. 불변 배포/회계 연결, 별도 coordinator, 명령 DB guard, 현재 owner/manager·멱등/revision, 학습과의 동시 예산 경쟁, 감사 실패 rollback, 미전송 예약 만료/중지/철회와 Unknown 보존을 검증한다. 기존 미확정 할당에 종료 시각·차감/환급 기록을 만들지 않는다. 공개 serving 실행은 여전히 비활성이다. schema029는 임시 DB에만 적용한다. 테스트 범위·결과와 환경 조회는 검증 JSON의 최종 수치를 따른다.

2026-09-18 / v0.39. 기반ef077f6. [추론 초안 계약](serving-drafts-contract.md), [인계](status.md)를 따른다. 이전 버전 기록은 당시 역사이며 과거 잔액을 합산하지 않는다.

## v0.39 현재 판정 — 실제 추론 수용 실행기 준비

[계약](inference-trial-contract.md), [검증 JSON](../evidence/inference-trial-2026-09-18.json). 고정 모델 파일 hash·환경/공간 gate·두 rank의 UID/container/engine/model 증거·인증/생성 요청·worker 손실/전체 교체·UID 정리/후속 GPU 관측을 자동화했다. 기본은 읽기 전용이며 --execute도 준비 실패를 우회하지 못한다. 합성 실행·장애 경계/프로세스 종료75개와 기존 계획/경계38개로113개를 통과했다. 전체1100개는 수집만 했다. ruff265파일·mypy179소스·OpenAPI 검증을 통과했다.

실제 서버에서 LWS1개·StatefulSet template2개를 dryRun=All/Strict로 검증하고 후속GET404를 확인했다. node/controller UID·Ready/현재 generation과 GPU 요청/compute process 부재를 다시 관측했다. workstation1 여유35.75GiB가 보수적 준비 기준39.42GiB보다 작아 모델 실행은 보류했다. 실제 압축 해제 크기는 미측정이다. GPU 작업·모델 요청·image pull·weight 다운로드·cache 삭제·지속 cluster 생성은0이다. 진단용 namespace가 아닌 lws-system dry-run이므로 trial namespace webhook 전체 검증으로 계산하지 않는다.

제품 API·schema028은 유지했고 이전293개 source/artifact와 고정42파일(기존 migration001..028 포함)이 그대로다. 기존6wheel/207 Python·SQL 소스가 현재와 일치함을 대조했으며 새 package build는 필요하지 않았다.18개 보존 DB는 중지 상태 조회만 했다. 최종298개 source/artifact hash와 raw 자료는 `.local/serving-v039`에 있다. 원본11hash·268요구를 유지한다.

실제 GPU 엔진 수용·중앙 serving quota/Credit 예약·GroupAttempt/endpoint·독립 fencing/정산은 아직 미완료다. 다음은 workstation1 공간 확보 후 고정 검증기를 실제로 실행하고, 그 결과를 토대로 R-04c2/3을 연결하는 순서다.

## v0.38 과거 판정 — 추론 초안·정책 사전 점검

[계약](serving-drafts-contract.md), [검증 JSON](../evidence/serving-drafts-2026-09-18.json). R-04c1 배포 초안 create/list/get/preflight/stop과 Python client/CLI를 구현했다. 현재 권한·소유자/manager 제한·멱등·revision·감사 rollback,6quota·4Credit scope·프로젝트 계정·기존 학습 hold/Unknown·UTC 월 경계·세 meter 정밀 견적을 검증했다. serving-lws 가격 종류를 추가했으며 일반 실행은 계속 비활성이다.

최종 독립 묶음은 추론 초안41개, migration 업그레이드17개, 기존 학습/quota/Credit 회귀141개, 계획/API/실제 HTTP CLI·경계40개로 총239개 통과했다. 전체1025개는 수집만 했다. 초기 시험은 테스트 SQL helper/percent escaping10건, 다음 묶음은 schema 기대값11건이 실패했으며 fixture/기대값 수정 후 해당 최종 묶음이 통과했다. ruff261파일·mypy179소스·OpenAPI 검증,6wheel/207 Python·SQL 소스 일치, 고정41파일 유지,293개 source/artifact hash를 확인했다.

schema028은 새 임시 DB에서만 검증했다.001..027 migration을 변경하지 않았고 기존18DB는 pg_ctl exit3으로 중지 확인만 했다. 기존 API 변경은 가격 kind의 serving-lws 추가뿐이며 추론 API4경로(5동작)를 추가했다. 클러스터 변경·GPU 실행·모델 요청은 이번 묶음에서0이다. 초안/점검은 reservation/hold/operation/outbox/endpoint를 만들지 않는다. 실제 GPU 엔진·원자 admission·그룹/endpoint·독립 deadline/정산은 미완료이며 workstation1 공간 준비는 답변 대기다.

## v0.37 Volcano/LWS 통합 기반·실제 CPU 수용

[통합 계약](volcano-lws-integration.md), [설치 검토서](volcano-lws-install-review.md), [검증 JSON](../evidence/volcano-lws-2026-09-18.json).

Volcano1.15.2/LWS0.10.0을 사용자 명시 승인 후 지정 테스트 클러스터에 설치했다. 새 manifest63개·Deployment4개를 유지한다. LWS 원본의 기본 replica2를 발견해 검토된 시험 자원 범위대로1로 낮추고 준비기에 명시했다. 최종4개 Deployment가 각각1 replica Available,9개 webhook의 namespace selector와 CA를 확인했다. default/root Queue와 인증서·controller Pod 같은 생성 자식은63개 외 별도다.

실제 서로 다른 workstation1/spark 노드에서 CPU probe를 검증했다. 그룹 요청500m에 Queue CPU250m인 동안10초간 부분 시작0, Queue1CPU 확장 후 두 Pod Ready, worker 삭제 후 leader/worker 모두 새 UID로 교체되어 다시 Ready가 됐다. 최종 시험의 이전2개/새2개 UID를 보존했다. 시험 namespace·Queue는 모두404로 정리됐다. 첫 시험은 typed-list 항목의 type metadata 생략을 처리하지 못해 중단됐으며 회귀 추가 후 수정했다. 첫 시험 자원도 정리됐다. 두 CPU 시험 모두 GPU 요청0이며 실제 모델 추론이나 중앙 Credit 수용 증거는 아니다.

API/client/실제 HTTP·CLI·manifest·권한/회계 불변 묶음39개(43.11초), 최종 관측/계획·경계38개(19.56초), 기존 API transaction/Credit/GPU/DDP/객체/복구 회귀117개(152.64초)를 통과했다. 실행 간 중복이 있으며 전체982개는 수집만 했다. ruff257파일·mypy176소스(CI 범위)·OpenAPI 기존 경로/schema 유지 및 계획 API1개 추가·6wheel/203 Python·SQL 소스 일치·schema027 유지·고정41파일을 검증했다.18개 보존 DB는 시작/migrate하지 않고 pg_ctl exit3만 확인했다. 원본11hash/268요구를 유지한다.

실제 vLLM 이미지 pull과 GPU 추론은 아직 하지 않았다. workstation1 여유 약36.19GiB가 보수적 준비 기준 약39.42GiB보다 작다. 압축 해제 실제 추가 크기는 미측정이며 기존 캐시를 지우지 않았다. 사용자에게 공간 확보 여부를 물었고 답변 대기 중이다. serving-plan은 PlannedNotAdmitted이며 quota/Credit/operation/endpoint를 만들지 않는다. serving=false, 독립 plan capability만 제공한다.

원시 기록 `.local/serving-v037`, 성공 CPU `.local/lws37b`, 첫 실패 `.local/lws37`, wheel `.local/wheels-v037`. 최종 source/test/API/lock/example287개 hash를 대조했다. 새 영구 DB나 migration은 만들지 않았다. 기존 로그/ETA 후속보다 사용자가 선택한 실제 멀티노드 추론 통합을 우선한다.

## v0.36 명시 Pod 로그 접근

[로그 계약](pod-log-contract.md), [검증 JSON](../evidence/pod-logs-2026-09-18.json).

명시 신규 workload/project-log-reader@1·불변 profile·schema027, 별도 access-logger/23권한 검증·활성화/회수, Pod UID/controller/containerID 재검사, bounded NDJSON API/Python client/CLI·감사 기록을 구현했다. observer403·타인404·명시 project 위임·같은 이름 새 UID404를 실제 클러스터에서 확인했다. 실행 중 로그를 받은 후 접근 회수로 연결이 0.086초에 종료됐다(개발 gate2초, 운영 SLO 아님).

최종 새 CPU 작업2개가 Finished/Succeeded/ReleaseVerified/Final로 정산됐고43,000μC 차감·357,000μC 잔액·hold/열린 interval0이다. 로그 열람 전후 회계가 같고 승인된 로그 요청 감사4건을 확인했다. 전용20자원·Job/Pod·scheduling-gated 교체 Pod 잔여0, 세 SA token401·토큰/키/성공 DB 삭제를 확인했다. 이번 전체4회 실제 시험은 CPU8개·교체 Pod1개/GPU0·클러스터 설치0이다. 각 시험의 Credit 잔액은 합산하지 않는다.

관련 회귀174개(345.79초), 기존 reader/watch/follow/gateway 호환174개(315.74초), 수정 후 로그47개(93.74초), 최종 TLS/형식19개(2.81초)를 통과했다. 실행 간 중복이 있으며 전체948개는 수집만 확인했다. ruff248파일·mypy171소스(CI 범위)·OpenAPI snapshot·6wheel/198 Python·SQL 소스 일치·기존40고정 파일을 검증했다. 기존 API 경로는 그대로이며 새5경로와 두 profile enum만 확장됐다. 원본11hash/268요구는 유지한다.

첫3회 실제 시험은 Kubernetes API의 Accept:text/plain serializer 협상406 때문에 로그를 읽지 못했다. 세 번째 진단으로406과 신원5회 조회0.103초를 분리 측정하고, 요청 Accept를 wildcard로 바꾸되 응답은 text/plain·identity encoding으로 엄격히 검사하도록 수정했다. 로컬 TLS fixture도 이406을 재현한다. 실패 시험들의 CPU2개씩은 각각43,000/44,000/43,000μC Final 정산됐고 자원/세 SA를 정리했다. `.local/logs36/postgres`, `.local/logs36b/postgres`, `.local/logs36c/postgres`는 중지·보존하며 기존15개와 합쳐18개 DB의 pg_ctl exit3을 확인했다. 이전 DB를 열거나 migrate하지 않았다.

원시 기록 `.local/logs-v036`, 성공 실제 실행 `.local/logs36d`, wheel `.local/wheels-v036`; 최종 source/test/API276파일 hash를 대조했다. 최대30초/256KiB·ASCII JSON escaping·현재 승인 재검사·자동 재연결 없음. 일반 container/sidecar·로그 보관/검색·운영 OIDC/HA는 미완료다. GPU/DDP runtime container mapping은 코드에 있지만 이번 실제 로그 검증은 CPU뿐이다.

## v0.35 native Kubernetes watch

[watch 계약](native-watch-contract.md), [검증 JSON](../evidence/native-watch-2026-09-18.json). v1 reader는 get/list로 유지하고 opt-in v2 watcher를 별도 검증/활성화한다. 현재 observer의 Job/Pod 요약만 실제 이벤트로 전달한다. scope·승인 세대에 묶인 opaque cursor, list/event-RV, BOOKMARK,410/새 list, 재시작 경계를 구현했다. follow와 연결/동기 worker 한도를 공유하며 매 전송 전 및 idle 중 현재 권한·scope UID를 확인한다. 로그 권한과 schema는 늘리지 않았다.

실제 두 CPU 작업이 Finished/Succeeded/ReleaseVerified/Final로 정산됐다. 최종 실행 차감43,000μC·잔액357,000μC·hold/열린 interval0이다. 전용 access-watcher의23개 권한 검사, list→실제 변경 이벤트·cursor 재연결·타 lease cursor410·실제 kubectl·연결 중 회수0.373초(개발 수용2초 이내)·API 재시작 후410/새 list·기존 UID DELETED/같은 이름 새 UID 제외·접근 전후 회계 불변을 통과했다. 전용15자원 및 Job/Pod/교체 Job 잔여0, 두 SA token401·임시 DB/토큰/키 삭제를 확인했다. 최종 CPU2개/suspended Job1개/GPU0·클러스터 설치0이다.

관련 회귀207개가405.38초에 통과했고, 최종 native watch38개가88.25초에 통과했다. provider/import 경계26개도 통과했다. 이 실행들은 중복을 포함하며 전체899개는 수집만 확인했다(전체 suite 재실행 아님). ruff240파일·mypy167source(CI 범위)·OpenAPI 불변·6wheel/193 Python·SQL 소스 일치·schema026·고정40파일·원본11hash/268요구를 유지했다.15개 보존 DB는 시작/migrate하지 않고 중지 상태만 확인했다.

첫 실제 실행은 kubectl JSON의 공백을 가정한 검증 오류로 중단됐다. 로컬 TLS/실제 kubectl로 원인을 재현하고 JSON event parsing으로 수정했다. 이 실행의 CPU2개도 Final 정산43,000μC였으며 최종 실행 잔액과 합산하지 않는다. namespace/SA는 정리했고 `.local/watch35/postgres`는 실패 증거로 중지·보존한다. 초기 unit/integration fixture 오류와 build cache/의존성 복구 이력은 검증 JSON에 기록했다.

원시 기록 `.local/watch-v035`, 최종 실제 실행 `.local/watch35b`, wheel `.local/wheels-v035`. 최종 source/test/API267개 hash를 대조했다. 회수 시간은 개발 환경 연결 종료 관측이며 운영 p99 또는 최종 network byte 차단 보장이 아니다. 다음은 명시 log profile/전용 신원·Pod UID/container 고정·chunk 검증을 한 묶음으로 구현하는 R-07b4-b2-l이다.

## v0.34 권한을 재검사하는 연속 상태 조회

[stream 계약](stream-follow-contract.md), [검증 JSON](../evidence/stream-follow-2026-09-18.json). R-07b4-b1 설계와 b2-a sampled NDJSON follow를 구현했다. 현재 observer 요약 권한을 그대로 사용하며 native Kubernetes watch/로그 권한은 추가하지 않았다. Python client/CLI·OpenAPI·capability를 연결했다.30초/0.5초 재인가·0.75초 검사/0.25초 send·64KiB 프레임/512KiB 연결·lease2/process8·동기4/queue0 상한을 두고, 취소된 동기 작업은 실제 종료 전까지 슬롯을 유지한다.4개 헤더 미들웨어를 body 버퍼 없는 pure ASGI로 통합했다.

실제 두 CPU 작업이 Finished/Succeeded/ReleaseVerified/Final로 정산됐고 차감43,000μC·잔액357,000μC·hold/열린 interval0이다. client/CLI 본인 연속 조회·타인404·연결 중 회수0.373초(개발 수용2초 이내)·같은 이름의 새 suspended Job UID 제외·접근 전후 회계 불변을 통과했다. 새 CPU2개/suspended Job1개/GPU0·설치0이며 전용 namespace/RBAC/Job/Pod 잔여0, 전용 SA token401과 새 DB/토큰/개인 키 삭제를 확인했다.

관련211개 회귀는492.02초에209통과/fixture2실패였다. 불변 credential 원장을 바꾸려던 시험을 현재 세션 만료 주입으로 수정했고, 추가 엄격 decoder 검사까지 포함한 연속 조회36개가65.29초에 통과했다(기존 경고2개). 기존 Job snapshot fixture의 누락된 JobList 타입도 수정하고 해당1개를 재검증했다. 수정 재검을 포함해212개 고유 검사를 검증했으며 미해결 실패는0이다. 전체861개는 수집만 확인했다. ruff234파일·mypy164source·6wheel/190 Python·SQL 일치·기존 API paths/schemas 불변·follow 경로1개 추가·schema026·고정40파일/원본11hash/268요구를 확인했다. 보존 DB14개는 시작/migrate하지 않고 중지 상태만 확인했다.

초기 빠른 단위 fixture2개는 지나치게 짧은 검사 시간 때문에 실패해 시험 시간만 조정했고 이후20개를 통과했다. 첫 integration은 만료 fixture의 schema 오류1개였고 그 다음 불변 이력 trigger 거절을 확인해 현재 세션 만료 주입으로 바로잡았다. 제품 이력 보호를 약화하지 않았다. 최종 code/test/API261개 hash와 배포물을 대조했다. 최초 hash 고정 뒤 변경은 기존 Job fixture1개뿐이며 재검 후 hash를 갱신했다. 원시 로그 `.local/stream-v034`, 실제 여정 `.local/follow34`, wheels `.local/wheels-v034`. 운영 분산 SLO·최종 네트워크 byte cutoff·native watch/log 완료로 계산하지 않는다.

## v0.33 실제 두 사용자 CPU·TLS gateway 수용

2026-09-18. 기반9066d2a. [수용 계약](gateway-live-contract.md), [sanitized 증거](../evidence/gateway-live-2026-09-18.json). agent에 명시 CA를 사용하는 HTTPS loopback 연결을 추가하고, 실제 typed list의 항목 TypeMeta 생략을 상위 목록 타입 검증 뒤 보완했다. 실제 UID/owner/controller·민감 필드 제거 규칙은 유지한다.

최종 두 CPU 작업 모두 Finished/Succeeded/ReleaseVerified/Final이며 차감44,000μC·잔액356,000μC, hold/열린 interval/부채0이다. 본인 Job/Pod·타인 거절·명시 project-observer·DB중단503/API재시작200·회수 후 새 kubectl 거절0.286초(상한2초)·자연만료401·같은 이름 새 UID 거절·발급429·회계 불변을 통과했다.

첫 실제 실행은 CPU2개·43,000μC 정산 후 목록 타입 오류로 실패했다. 정리 CAS 충돌은 기록된 UID의 자체 finalizer만 재시도해 해결했다. 다음 준비는 Unix socket 경로 상한 때문에 workload 없이 실패했으며 사전 검사를 추가했다. 세 번째 실행은 CPU2개·43,000μC 정산·접근/회수/만료까지 통과했으나 교체 도구의 같은 목록 타입 가정을 수정해야 했다. 실패 기록은 보존하고 네 번째 여정에서 전체 수용을 통과했다. 합계 실제 CPU6개·suspended 교체 Job1개·GPU0·설치0이다. 네 scope의 bootstrap60개와 모든 실행/교체 객체를 정리했으며 각 전용 SA token401, 잔여0이다. 성공 DB는 삭제했고 실패 시험 DB3개는 중지 상태로 보존했다. 역사11DB는 시작/migrate하지 않았다.

최종 관련200개 회귀가285.79초에 통과했다(기존 경고2개). 전체825개는 수집만 확인했고 이번에 전체 회귀를 재실행하지 않았다. ruff225파일·mypy159source·OpenAPI 불변·6wheel/185 Python·SQL 일치·고정40파일·역사11DB 중지·최종252파일 hash 보존을 확인했다. 첫 관련186개 실행은 개발 중 subprocess와 이미 로드된 fixture 버전이 달라1개 실패했으며 최종 고정 소스200개 재실행으로 대체했다. 그 사이 reader89개/정리·typed list20개도 통과했다. API/schema026·과거 Unknown 회계는 변경하지 않았다. 원시 로그는 `.local/cluster-acceptance-v033`, 최종 여정은 `.local/access33c`, wheels는 `.local/wheels-v033`다. 회수 수치는 로컬 새 요청의 관측이며 stream 또는 운영 분산 SLO가 아니다.

## v0.32 제한 Kubernetes gateway·kubeconfig·CLI exec

기반3e65b88. [gateway 계약](kubernetes-gateway-contract.md)과 [검증 JSON](../evidence/kubernetes-gateway-2026-09-18.json)을 따른다. 현재 Active 소유자·attempt 확인 뒤 고정 loopback HTTPS server/CA descriptor와 exec 발급을 연결했다. discovery까지 현재 권한을 검사하고 허용 UID의 Job/Pod 목록·이름 조회만 제공한다. 파일은 token 없이 원자0600 게시하며 변조된 server/CA·TLS 우회·SNI/proxy·비대화형 계약을 확인한다. OIDC/운영 gateway는 아직 아니다.

초기 권한/파일/프로토콜28개68.05초 통과. 첫 실제 kubectl 여정은 Pod/Job 조회·기본 표 출력까지 통과했으나 열린 TLS 연결 때문에 API 종료가10초를 넘어23.99초에 실패했다. graceful shutdown을5초로 제한했고 gateway29개(실제 kubectl 포함)88.10초를 통과했다. 추가 DB 단절/잘못된 origin6개를 포함한 전체797개 회귀는1418.68초에796개 통과/기존 만료 fixture1개 실패였다(기존 경고2개). 두 clock_timestamp 호출의 미세 차이로60초 DB CHECK를 넘은 시험 데이터를 statement_timestamp로 수정했고 관련 세션45개가126.08초에 모두 통과했다. 제품 코드·DB 제약은 그대로다. 새 gateway35개와 보정 후 전체797개 고유 항목을 검증했으며 미해결 실패는0이다. 전체 수집 뒤 변경은 이 fixture 파일1개뿐이고 나머지246개 코드/시험/API hash는 동일하다. 관련 묶음은 중복 합산하지 않는다.

설치된 kubectl v1.35.3이 생성한 kubeconfig의 CLI exec를 호출하고, 실제 loopback TLS API에서 단기 token을 발급받아 별도 TLS fixture upstream의 허용 Pod/Job만 조회한다. 재시작 후 조회와 lease 회수 후 실패, 민감 spec/annotation 제거·다른 UID 제외·중간 회수 buffer 폐기를 확인했다. API/CLI/upstream 어느 출력에도 제품 token/SA token을 내보내지 않는다. 허용 ExecCredential stdout만 짧은 token을 담는다. 실행 클러스터의 새 workload/사용자 격리를 검증한 결과가 아니다.

ruff220파일·mypy159source·OpenAPI current. 6wheel의185 Python/SQL 항목과 소스가 일치한다. 기존 API paths/schemas를 유지하고2paths/2schemas를 추가했다. schema026 유지, 과거26 migrations·고정 코드40개 및 원본11hash/268요구를 보존한다. 보존11DB는 열지 않고 pg_ctl exit3 상태만 확인했다. 이번 실제 cluster 호출·CPU/GPU Job·설치·새 영속 DB는0이다. 기존 v0.31 cluster 관측과 과거 실패/Unknown 회계를 그대로 유지한다.

다음은 R-07b4-a 실제 두 사용자·각 CPU workload·명시 project 위임·UID 교체·회수/만료·DB/API 단절 수용이다. 운영 endpoint/CA·OIDC·stream·외부 restore anchor·HA/부하·일반 학습/추론은 후속이다. 원시 로그는 `.local/cluster-gateway-v032`, 패키지는 `.local/wheels-v032`이며 [검사 코드](../../tests/test_kubernetes_gateway.py)를 따른다.

## v0.31 사용자 세션·전용 cluster 인증·제한 snapshot

R-07b2-N3와 첫 제한 조회 API/client/CLI를 구현했다. 별도32byte 키·issuer/epoch·MAC domain과 gpu-platform:cluster-reader:v1 audience를 사용한다. DB의 과거 다른 audience key/epoch 재사용도 거절한다. 현재 key 파일 변경/삭제는 기존 process를 차단한다. 승인 metadata와 schema026 Provisioning/Active/Failed는 별개이며 lease/provider/issuer 세대와 기한을 고정한다.

Provisioning을 먼저 commit해 이전 세션을 닫고 DB lock 밖에서 전용 upstream 신원/권한을 검증한다. 완료 전 현재 승인·구성·기한을 재확인한다. crash/감사 실패는 차단 상태로 남고 동일 key는 I/O를 반복하지 않는다. 소유자에게만 최대60초 token을 발급하며 raw token은 DB·감사·cache에 저장하지 않는다. token_hash는 당시 불변 session event/binding에 연결한다. 사용자당 provision5회/60초, lease당 발급10회/60초다.

새 snapshot endpoint는 cluster token만 받고 허용 Job/Pod UID·scope/controller를 검증해 최소 metadata/status만 반환한다. owner와 명시 project-observer를 구분하고 각 I/O 전후 및 최종 응답 전 재인가한다. 조회 중 회수/재검증된 buffer를 버린다. 기존 lease 응답의 credentials_available/provisioning_state를 현재 세션으로 투영했으며 관리자 metadata 열람은 사용자 대리 발급이 아니다.

전체762개가1304.76초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 새 세션 검사45개와 schema025→026 조합1개를 추가했다. 관련 묶음은 중복 합산하지 않는다. ruff216파일/mypy156source/OpenAPI,6wheel/182source·SQL 일치,39고정파일/원본11hash/268요구 보존을 확인했다.

초기 세션/경계30개75.10초가 통과했다. 확장 관련151개에서는150개 통과/1개 실패였고, 원인은 worker 테스트용 cursor key의32자 미만 설정이었다. fixture를 수정했으며 제품 검사 기준은 유지했다. 이후 세션44개120.83초가 통과했고, 최종 binding/FK 보강 후 이력·채워진 DB 업그레이드·Job snapshot3개11.06초를 통과했다. 최종 전체 회귀는 고정된 source/test hash로 수행했다.

로컬 실제 HTTPS upstream을 포함한 loopback HTTP/client/CLI에서 provider/issuer 활성화→세션→발급→허용 Pod 조회→API process 재시작→같은 token 조회→회수 후403을 검증했다. CLI/upstream 요청에 사용자 token이 노출되지 않았고, 같은 프로젝트의 두 사용자 본인 작업과 명시 위임을 구분했다. 실제 Job/Pod UID·command/observation과 provider/issuer/lease/event가 있는 schema025를026으로 반복 업그레이드해 보존했다. 읽기 전후 예약/회계/Credit/조사 데이터도 불변이다.

실제 test cluster에서는 `gpu-platform-dev-p-reader-v030-b5ceb0594d`와 최종 코드의 `gpu-platform-dev-p-reader-v030-2fdfa7b476`에서 각각 전용 읽기 SA·임시 중앙 DB를 연결했다. 이름의 v030은 재사용한 bootstrap 도구 prefix다. 중앙 agent/scope 등록→실제 provider 신원/19권한 검증·활성화→lease/세션→발급→DB 재연결→회수를 통과했다. 타 사용자 발급404, 미등록 attempt404, 회수 cluster token403, 삭제 후 SA token401이다. Secret/ConfigMap 실제 list403과 생성6개 자원의 UID 삭제/404·잔여0, 임시 DB·token 파일 제거를 확인했다. 첫 여정 뒤 binding 이력/FK를 보강했고 두 번째는 최종 코드로 재검증했다.

이번 실제 workload/CPU/GPU Job·이미지 설치·새 영속 DB는0이다. 실제 실행 객체 snapshot·Kubernetes 호환 gateway/kubectl·두 사용자 실제 workload 격리는 미검증이다. 로컬 TLS fixture의 객체 조회와 실제 클러스터 중앙 인증 통합을 구분한다. cluster UID/직접 CA와 세 node UID/Ready를 확인했고 GPU 점유·드라이버/저장소 상세는 다시 측정하지 않았다.

개발 호스트 san-Precision-5820-Tower/Python3.12.10, 보존11DB는 pg_ctl exit3이며 열거나 migrate하지 않았다. 과거 Unknown·열린 회계·실패 이력을 보존한다. 기존 API paths는 그대로이며 AccessLeaseView의 두 필드만 확장하고6paths/3schemas를 추가했다. 원시 로그/패키지/보존 검사는 `.local/cluster-access-v031`, 공유 결과는 [검증 JSON](../evidence/cluster-sessions-2026-09-18.json)이다.

다음은 R-07b3 제한 Kubernetes 호환 경로·고정 gateway TLS/주소·credential 없는 kubeconfig/CLI exec와 b4 실제 두 사용자/회수/stream 수용이다. 현재 cluster_reader만 experimental이며 광의 cluster_access는false다. OIDC/restore anchor·운영 키·HA/부하·일반 학습/추론은 남아 있다.

## v0.30 고정 TLS·전용 신원 검증·provider 활성화

R-07b2-N1/N2를 구현했다. 숫자 IP HTTPS origin·명시 CA·전용 access-reader SA를 고정하고 네 GET 경로/고정 SSR·SSAR POST만 허용한다. 환경 proxy/CA/kubeconfig, redirect·압축·비JSON·2MiB 초과와 요청5초/전체 검증30초 초과는 거절한다. 실제 신원/SA UID/groups·cluster/namespace UID와19개 대표 권한 조합을 확인한다. 모든 가능한 RBAC 조합의 완전 증명은 아니다.

schema025의 Checking을 네트워크 전에 commit하여 이전 Active를 닫는다. 검증 완료/별도 활성화·회수는 현재 관리자/agent/구성/기한·CAS와 감사에 묶인다. proof는 시작 시각부터300초이며 crash나 완료 감사 실패는 Checking으로 차단한다. 동일 key는 현재 결과를 반환하고 새 네트워크를 실행하지 않는다. token 파일 부재에서도 회수 가능하고 과거/Revoked epoch 재사용은 금지한다. API/client/CLI와 private reader를 결합했으며 worker는 provider 비밀 파일을 읽지 않는다.

최종 관련68개가58.58초, 전체716개가1164.19초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 새 provider 검사64개와 schema024→025 조합1개를 추가했다. 겹치는 시험은 합산하지 않는다. ruff208파일/mypy150source/OpenAPI,6wheel/175source·SQL 일치,38고정파일/원본11hash/268요구 보존을 확인했다.

초기 관련73개71.86초, 보강 중 관련109개146.62초, crash/감사/채워진 실행 UID upgrade3개9.03초를 별도 통과했다. 최종68개는 모든 추가 코드 이후 검사다. 전체 회귀 동안 source/test hash를 고정했고 기존 API paths/schema는 바꾸지 않았다(추가4paths/1schema). 로컬 실제 TLS upstream을 포함한 HTTP/client/CLI 검증→활성화→API 재시작→회수와 조회 도중 회수된 buffer 폐기를 검사했다. 실제 실행 UID/commands/observations·회계 데이터가 있는 schema024를025로 반복 전환해 보존했다.

실제 테스트 클러스터 UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`과 직접 API CA를 재확인했다. Rancher bootstrap credential은 메모리에만 사용하고 provider에는 새 전용 SA token을 전달했다. 첫 scope `gpu-platform-dev-p-reader-v030-806179482f`, 최종 source scope `gpu-platform-dev-p-reader-v030-44b5984451`에서 신원·19개 권한 검사·빈 Pod/Job 목록, 실제 Secret/ConfigMap list403, 계정 삭제 후 token401을 확인했다. 각6개 자원을 UID 조건으로 삭제하고404·잔여0·token 파일 제거를 확인했다. 첫 시험은 전송층 POST 본문 allowlist 최종 보강 이전이고 두 번째는 최종 코드로 재검증했다.

workstation1/spark-6bd6/workstation2의 UID와 Ready=true를 확인했다. GPU 점유·드라이버·저장소/네트워크 상세를 다시 측정한 것은 아니다. 실제 CPU/GPU Job·이미지 설치·새 플랫폼 영속 DB는0이다. 이번 실제 시험은 reader upstream 인증/RBAC/정리이며 실제 cluster와 중앙 DB activation의 결합, 실제 사용자 gateway/kubeconfig·다중 사용자 격리 수용은 아직 없다. 대표 SSAR 검증과 실제 음성 GET 결과도 구분한다.

개발 호스트 san-Precision-5820-Tower/Python3.12.10. 보존11DB는 pg_ctl status exit3이며 열거나 migrate하지 않았다. 과거 Unknown·열린 회계·실패producer를 보존한다. 원시 로그·패키지/보존 검사는 `.local/reader-provider-v030`, 공유 결과는 [검증 JSON](../evidence/reader-provider-2026-09-18.json)이다.

다음은 R-07b2-N3 별도 cluster audience·lease Provisioning/Active, 이어 b3 제한 gateway·credential 없는 kubeconfig/CLI exec와 b4 실제 두 사용자/회수/stream 수용이다. 기존 probe audience·cluster_access=false를 유지한다. OIDC·운영 endpoint/TLS·restore anchor·HA·일반 학습/추론은 남아 있다.

## v0.29 실행 객체 신원·제한 조회 구성요소

schema024는 agent의 불변 command/observation에 연결된 Job/Pod UID 증거를 append-only로 저장한다. CPU/GPU optional execution 필드와 기존 DDP group을 사용하며 관측·UID 기록·ACK를 한 트랜잭션으로 처리한다. 이름/label/수동 inventory context 연결로 과거 소유권을 추측하지 않는다. 연속 ACK가 확인된 UID만 반환하고 scope/Job/Pod 충돌 시 기존 기록과 ACK를 보존한다.

새 제품 로그인 API/client/CLI는 현재 승인된 lease owner만 사용한다. workload-observer의 본인 작업과 명시 project-observer의 project 작업을 구분한다. 현재 principal/membership/agent/승인자·대상 pin/TTL을 검사하며 관리자 대리 사용, 타인 lease/attempt, query/Impersonate 확대를 거절한다. 응답은 중앙 증거 metadata이며 live_observation=false다.

내부 RestrictedObjectReader는 고정 binding·get(path) port로만 Job/Pod snapshot을 소비한다. UID/controller·namespace/cluster pin을 확인하고 민감 필드를 제거하며 순서 누락/UID 교체/부정 응답/continue·크기 초과를 거절한다. I/O 이후 권한을 다시 확인하여 조회 중 revoke된 buffer를 반환하지 않는다. 실제 network transport·최소권한 SA/TLS·provider 활성화는 아직 없으므로 public gateway나 실제 cluster 수용으로 계산하지 않는다.

최종 관련120개가238.79초, 전체651개가1076.07초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 새 객체 검사35개와 schema023→024 조합1개를 추가했다. 겹치는 시험을 합산하지 않는다. ruff199파일/mypy144source/OpenAPI,6wheel/168source·SQL 일치,37고정파일/원본11hash/268요구 보존을 확인했다.

실제 loopback HTTP/CLI objects 조회→API 재시작→동일 증거→회수 후403을 확인했다. CPU/GPU fixture의 UID 기록과 실행 중 DDP fixture의4개 객체·2rank를 검사했다. DDP GPU2/180,000μC hold·잔액/원장/구간·scope는 읽기 전후 불변이다. schema023까지의 기존 lease/event·scope/link/report/checkpoint 이력을 임시 DB에서024로 업그레이드해 보존했고 UID를 자동 backfill하지 않았다.

초기 관련82개는118.68초에 통과했고 최종 관련 묶음에는 추가 HTTP/CLI·부정 투영·GPU/DDP 검증을 포함했다. 전체 회귀 동안 source/test hash를 고정했다. 기존 API paths는 유지하고 endpoint1개/schema3개를 추가했다. 기존 Result schema에 optional execution만 추가했으며 server/migration을 agent보다 먼저 갱신해야 한다.

개발 호스트 san-Precision-5820-Tower/Python3.12.10. 원격 cluster 호출/실제 CPU·GPU Job/설치/새 영속 DB는0이다. 보존11DB는 pg_ctl status exit3이며 열거나 migrate하지 않았다. 이전 Unknown·열린 회계·실패producer 이력을 보존한다. 원시 로그·패키지/보존 검사는 `.local/execution-objects-v029`, 공유 요약은 [검증 JSON](../evidence/execution-objects-2026-09-18.json)이다.

다음은 R-07b2의 전용 network transport/provider 활성화·별도 cluster audience와 Active gate다. 이어 제한 kubeconfig/exec auth, 실제 두 사용자 격리/회수와 watch/log를 검증한다. probe audience와 cluster_access=false는 그대로이며 OIDC/운영 TLS·키/외부 restore anchor·일반 학습/추론은 남아 있다.

## v0.28 개발용 단기 발급자·현재 권한 gate

R-07b1의 local issuer와 별도 current-authority port를 schema023·application/adapter/HTTP/client/CLI로 구현했다. tenant/issuer 현재 binding·사용 epoch·token_hash만 기록하며 단기 token 원문은 DB/감사/멱등 cache에 없다. config의 외부32byte 키·epoch와 명시적인 admin 활성화를 요구한다. 서명 키는 API만 읽고 worker/openapi는 읽지 않는다.

MAC/domain 검증만으로 허가하지 않고 DB 발급 기록·60초 TTL/lease 기한·현재 lease revision/generation·principal/membership/agent/승인자 권한·대상 pin을 재검사한다. owner만 발급하며 admin 대리 발급은 거절한다. lease당60초/10건을 동시 요청에서도 지키며 감사 실패·DB 장애는 rollback/거절한다. 권한 확인 consumer와 회수는 tenant guard로 직렬화된다.

새 외부 key/epoch와 DB binding이 불일치하면 발급/gate503이며 활성화 후 구 프로세스와 구 token을 막는다. 사용한 epoch 재활성화는409다. 현재 외부 epoch를 유지한 DB binding rollback을 시험했다. DB+설정/키 동시 rollback의 자동 감지·HA/외부 anchor·운영 전체 restore는 수용하지 않았다.

관련86개가174.29초, 추가 인가/회수 동시성1개가3.77초, 최종 전체615개가991.44초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 새 credential 검사33개와 schema022→023 조합1개를 추가했다. 겹치는 검사는 합산하지 않는다. 실제 HTTP/CLI 재시작·epoch 교체·재활성화·회수, 실행 중 DDP fixture GPU2/180,000μC hold·잔액/원장/구간·scope 불변을 확인했다. ruff193파일/mypy139source/OpenAPI,6wheel/162source·SQL 일치,36고정파일/원본11hash/268요구 보존을 확인했다. 보존11DB는 pg_ctl status exit3이며 열거나 migrate하지 않았다.

실제 loopback HTTP/CLI 여정에서 issuer 활성화→probe→서버 재시작→외부 epoch 변경→활성화 전503→재활성화→과거token401→새probe→lease 회수 후 거절을 확인했다. CLI stdout/stderr에 token 형식이 없고 검증된 grant만 출력된다. schema022의 기존 lease/event와 scope/조사 link/report/checkpoint가 있는 임시 DB를023으로 두 번 migrate하여 보존하고 issuer/credential 자동 생성0을 검사했다.

기존 API path/schema는 의미상 유지하고 URI4개/operation4개/schema5개를 추가했다. 기존 credential 미지원 검사를 opt-in 비활성503 검사로 대체했다. 첫 관련70개도 통과했으며 이후 실제 HTTP/CLI·활성화 원자성·추가 발급 부정/TTL·회수 동시성 검사를 보강했다. 검사가 겹치는 실행 수를 합산하지 않는다.

개발 호스트 san-Precision-5820-Tower/Python3.12.10을 확인했다. 임시 PostgreSQL·Kubernetes fixture·loopback API/CLI를 사용했으며 원격 cluster 호출/CPU·GPU Job/설치/새 영속 DB는0이다. 보존11DB는 status 조회만 했고 열거나 migrate하지 않았다. 기존 Unknown/열린 회계·실패producer와 원본268요구/11hash를 보존했다. 원시 자료는 `.local/access-issuer-v028`, 공유 요약은 [검증 JSON](../evidence/access-issuer-2026-09-18.json)이다.

이 credential은 개발 probe audience 전용이다. Kubernetes 객체 provider·UID 소유권/필터·upstream 최소권한·Provisioning/Active·kubeconfig/ExecCredential·watch/log·OIDC·운영 TLS/키 관리와 restore gate는 남아 있다. cluster_access=false이며 실제 test cluster 접근 성공으로 표시하지 않는다.

## v0.27 AccessLease metadata lifecycle

R-07a를 별도 Identity service/port/PostgreSQL adapter/DTO·client·CLI와 schema022로 구현했다. 중앙 agent/inventory 대상 pin과 현재 membership을 확인하고 요청·승인·거절·갱신·회수·목록/이력을 제공한다. Approved는 metadata 승인이다. 실제 issuer/gateway·kubeconfig/token 발급이 없으며 `cluster_access=false`를 유지한다.

저장 state와 현재 effective_state를 구분하고 DB clock 만료·principal/membership/agent/approver revision 변화에 따라 즉시 만료/무효화를 표시한다. 갱신은 재승인과 generation 증가를 요구하고 최초24시간 상한을 늘리지 않는다. disable→restore로 이전 승인을 재활성화하지 않는다. TTL 검토와 실제 UPDATE 사이에 기한이 지나도 갱신이 거절된다.

현재 권한·tenant guard·If-Match·멱등 key 검사와 lease/event/audit/멱등 ID의 원자 저장을 시험했다. 재시도는 현재 lease를 반환하므로 회수 후 과거 Approved 결과를 되살리지 않는다. 다른 owner/tenant·privileged profile·다른 대상 UID·TTL 확대를 차단한다. lease 조회/회수는 본인과 현재 local admin에게 허용하며 membership 제거 후에도 본인 metadata 정리는 가능하다.

관련97개가191.73초, 최종 소스 전체581개가915.13초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 새 lease 검사33개와 schema021→022 업그레이드 조합1개가 추가됐으며 겹치는 검사는 합산하지 않는다. 실제 HTTP/CLI 서버 재시작·재전송과 DDP fixture GPU2/180,000μC hold·잔액/원장/구간·scope 불변을 확인했다. ruff187파일/mypy134source/OpenAPI,6wheel/156source·SQL 일치,35고정파일/원본11hash/268요구 보존을 확인했다. 보존11DB는 pg_ctl status exit3이며 열거나 migrate하지 않았다.

schema021의 scope/event·조사 context link·report/checkpoint가 있는 임시 DB를022로 두 번 migrate하여 자료 보존과 자동 lease 생성0을 확인했다. schema001~021·SDK·고정 프로그램은 변경하지 않았다. 기존 API path와 schema는 의미상 그대로이며 새 URI7개/operation8개/schema7개를 추가했다. quota/Credit·workload·agent wire 변경은 없다.

첫 관련 실행은 기존 Actor 필드 연결 오류로21실패/27통과였다. 이를 Actor.id와 typed service/adapter로 수정했다. 단일 재현 이후 unsupported endpoint의405 기대값, membership 변경의PUT 테스트 호출을 수정했고 타입 annotation 편집 중 발생한 syntax 오류도 lint에서 검출·수정했다. 초기 실패 로그도 보존하며 성공으로 합산하지 않는다.

이번은 임시 PostgreSQL·Kubernetes fixture·실제 loopback API/CLI만 사용했다. 개발 호스트 san-Precision-5820-Tower/Python3.12.10을 확인했다. 원격 cluster 호출/CPU·GPU Job/설치/새 영속 DB는0이고 기존11DB를 열거나 migrate하지 않았다. 기존 Unknown/열린 회계·v0.20 실패producer는 그대로 보존했다. 원시 로그는 `.local/access-leases-v027`, 공유 요약은 [검증 JSON](../evidence/access-leases-2026-09-18.json)이다.

실제 gateway/issuer·OIDC·독립 운영 권한·제한 kubeconfig/exec auth·Kubernetes 객체 필터/stream 회수·DB restore epoch/키 회전·HA/부하는 후속이다. 최종 조회의 approval을 실제 접근 허가로 쓰지 않는다.

## v0.26 scope·attempt 조사 참고 연결

G-02d의 `OperatorContextOnly` 관계를 migration021·application/port/PostgreSQL/transport·client/CLI로 구현했다. 불변 중앙 명령의 source/cluster/namespace와 attempt→agent binding, 입력 source·namespace UID와 중앙 scope pin을 검사한다. 물리 Job/Pod 소유권을 추정하거나 orphan에 가짜 attempt를 만들지 않는다.

- 연결 당시 scope revision·scan seq/digest·전체 scan·실행/기존 사건 상태와 명령 ID/hash를 보존한다. 나중에 사건이 생기거나 상태가 바뀌어도 원본 snapshot은 그대로이고 목록의 current_*에 현재 상태를 표시한다.
- 현재 policy_admin, tenant/project 범위·활성 agent·현재 attempt·If-Match·멱등 key를 검사한다. 링크/event/감사/멱등 응답을 같은 transaction으로 기록한다. 같은 요청 경합은 효과1회, 다른 key의 같은 revision은 하나만 성공한다. 감사 실패는 전체 rollback한다.
- scope 상태/request ID와 기존 조사·회계는 그대로다. AttemptLinked timeline event와 scope revision만 증가한다. 대기 중인 해제 검토의 request/기한/digest를 바꾸지 않으며 기존 ACK 경로로 해제할 수 있다.
- 작업별 중앙 명령 binding 조회에는 agent/attempt/created_at/id 복합 인덱스를 추가했다. 기존 agent 전체 이력용 poll 인덱스와 분리했다. 대규모 부하 SLO를 실측한 것은 아니다.
- scope→workload 및 workload→scope API/client/CLI, 링크 상세, diagnostics 첫10개+다음 순번을 제공한다. 목록은 limit≤200/단조 position cursor로 큰 context 없이 조회한다. 현재 ACL을 매 요청 재검사한다.

### 검증 결과

새 연결 검사25개는 snapshot/현재 상태 분리·기존/후속 사건·잘못된 신원/binding·권한 철회·CAS/key 경합·감사 rollback·불변 행·bounded pagination·불완전 scan·실제 HTTP/CLI와 서버 재시작을 포함한다. 기존 report/checkpoint upgrade에 schema020→021 조합1개를 추가했다. 이전 scope/event와 보고/체크포인트 자료는 그대로이며 자동 link 생성은0이다.

관련 **75개가132.04초에 통과**했다. 실제 loopback 서버를 별도 프로세스로 재시작한 뒤 같은 CLI 연결 요청을 재전송해 원래 결과와 효과1회임을 확인했다. 양방향 CLI·client·diagnostics가 일치했다. DDP fixture의 GPU2 예약·180,000μC hold·잔액·원장·구간은 scope 연결과 해제 전후 그대로이고 작업은 Running을 유지했다. 별도 사건 fixture에서는 scope Clear 이후에도 attempt 사건 Open/ReleaseUnknown을 보존했다.

첫 연결23개 실행의3실패는 테스트의 SQL percent 이스케이프, TestClient의 예외 재전파 기대값, error envelope 접근을 수정했다. 제품 경로의20개는 그 실행에서 통과했고 이후 최종 관련75개를 다시 통과했다. 실패 기록도 보존한다. 전체547개가763.17초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 이후 명령 조회 인덱스를 보강한 최종 소스는 관련75개를144.63초에 다시 통과했다. 전체547개는 인덱스 보강 전이며 겹치는 대상 검사는 합산하지 않는다.

ruff181파일·mypy129source·OpenAPI를 확인했다. 새 API는 URI3개/operation4개, schema4개이고 기존 path 내용은 같으며 DiagnosticsView에 inventory_links만 추가했다. 6wheel offline build와 내부150개 Python/SQL의 소스 일치, migration021 포함을 확인했다. migration001~020·SDK·고정 학습/Job/relay 총34파일은 기반HEAD와 같다. 의존성/uv.lock 변경은 없다. 기존 실제 검증 도구의 DB 설명은 schema020 고정 문구를 제거하여 이후 버전에서도 잘못된 schema 번호를 표시하지 않게 했다(실행 흐름 변경 없음).

### 환경·보존·후속

개발 호스트 san-Precision-5820-Tower/Python3.12.10을 확인했다. 이번에는 임시 PostgreSQL과 fixture를 사용했으며 원격 cluster 호출/CPU·GPU Job/설치/새 영속 DB는0이다. 실행 클러스터의 최신 실측은 v0.25 증거이며 이번에 다시 측정한 것으로 표시하지 않는다.

과거10DB와 `.local/inventory-v025/postgres`까지11개를 pg_ctl status로만 조회해 모두exit3인 것을 확인했고 열거나 migrate하지 않았다. 기존 Unknown/열린 회계, v0.20 실패producer를 보존했다. 원본 handoff11hash·요구268행은 그대로다. 원시 로그/검증 자료는 `.local/inventory-links-v026`, 공유 요약은 [검증 JSON](../evidence/inventory-links-2026-09-18.json)에 남긴다.

관계는 조사 참고 자료다. agent UID에 근거한 실제 객체 소유권 자동 연결, 기존 연결의 정정/retention, 운영 OIDC·독립 inventory.review, AccessLease/gateway/제한 kubeconfig, 실제 partition·물리 fencing·독립 deadline·HA/부하는 남아 있다. 다음 묶음은 운영 권한과 AccessLease lifecycle의 구현 계약·API/CLI다. gateway가 준비되지 않은 상태에서 관리자 token 복사나 빈 kubeconfig로 발급 기능을 대신하지 않는다.

## v0.25 실제 중앙 inventory·CPU·Credit 여정

새 재현 도구 `scripts/validate_inventory_live.py`는 기존 DB/journal/result 재사용을 시작 전에 거절한다. 별도 API·worker·CLI·정상 agent 프로세스와 실제 Kubernetes를 사용하고, 중앙 ACK 응답 한 번만 request wrapper로 유실시킨다. worker가 도메인 거절을 일반 Problem으로만 저장하던 진단을 보강하여 InventoryQuarantined를 보존했다. migration/API 모양/가격·회계 알고리즘 변경은 없다.

### 실제 클러스터 결과

2026-09-18 09:53~09:55 KST, 새 namespace `gpu-platform-dev-p-inventory-v025`/UID `15abc804-925f-4633-9b1a-393bc8e2833a`에서 수행했다. 실행 노드는 기존 UID의 workstation1이고 기존 캐시 NGC25.09 AMD64 digest의 Python CPU sleep 프로그램을 사용했다. GPU0·CPU Job1·suspended orphan1·자동 workload 재시도0이다. 신규 설치/이미지 warmup은 없다.

- local opt-in→중앙 bind→빈 scan→자기 suspended orphan 발견을 확인했다. Job은 orphan1개, Pod0 상태에서 실제 제출된 Authorize를 중앙이 차단했고 문제가 남은 검토는409였다.
- orphan만 UID precondition으로 삭제했다. 최신 빈 scan에서도 quarantine은 유지됐다. 관리자 검토 후 중앙 ACK commit 응답을 한 번 유실시켰다. 중앙 Clear여도 local gate는 닫혀 있었고, 같은 journal 재개 후 기존 receipt·현재 permit으로만 열렸다. 재개는 실제 프로세스 crash 주입이 아닌 journal close/reopen이다.
- 그 동안 worker를 정지해 무관한 갱신을 배제하고 reservations/usage_intervals/ledger/credit_holds 전체가 검토/ACK 전후 같음을 확인했다. 이벤트 ClearRequested/ClearCommitted는 각각1회다.
- 실제 CPU workload는 Preparing→Running→Stopping→Finished/Cancelled/ReleaseVerified였다. Pod UID `2c3c4803-4e01-4e48-99ad-8c0f4e9cdbab`, Job UID `a62a52e0-adff-4ee4-8a6b-c6071778e628`다. 실제 할당09:54:51~09:55:03 KST의12초에 CPU3,000,000millicore-ms, memory3,221,225,472,000byte-ms, GPU0이다.
- 250m·1ms당1μC 가격으로 실제 차감12,000μC가 일치했다. 최초 hold90,000μC는 Released, 잔액188,000μC, unconsumed/provisional/현재 hold0, CPU/GPU/RAM 예약0, 열린 구간0이며 대조 consistent=true다. 과거 잔액과 합치지 않는다.
- agent cleanup 후 Job/Pod0, 운영자 확인에서 Service/PVC/Deployment0이었다. 이번에 만든10개 준비 자원은 UID·시험 annotation/resourceVersion을 확인하고 철거했다. namespace/전용 RBAC 부재와 SA200→401을 검증했으며 로컬 실행 토큰을 제거했다.

원시 자료는 `.local/inventory-v025/`에 보존한다. bootstrap/cleanup 계획·실행 코드·budget·preflight·결과·중지 DB·journal은 다음 세션에서 확인할 수 있다. 공유 가능한 요약과 파일 hash는 [실행 증거](../evidence/inventory-live-2026-09-18.json)에 있다. 관리자 kubeconfig와 token 원문은 Git/문서에 포함하지 않는다.

### 회귀·패키지·보존

새 도구의 과거 자료 재사용 거절과 잘못된 GPU/원장/hold/잔액/예약 증거 거절을12개 시험으로 추가했다. 기존 Stop 독립 시험에서 InventoryQuarantined 진단도 검사했다. 대상13개가3.27초에 통과했다. 최종 소스의 전체521개가701.84초에 통과했다(기존 Starlette/httpx/AnyIO 경고2개). 겹치는 대상 검사는 합산하지 않는다.

ruff177파일·mypy126source·OpenAPI snapshot·6wheel offline build를 통과했다. wheel 내부146개 Python/SQL이 최종 소스와 일치한다. migration001~020·SDK·고정 학습/Job/relay 총34파일이 기반HEAD와 같고 dependency/uv.lock도 그대로다. 원본 handoff11 hash와 요구268행을 보존했다. 과거10DB는 열지 않고 pg_ctl status exit3만 확인했다. 새 v0.25 DB도 exit3으로 중지·보존했다. 이전 Unknown/열린 회계와 v0.20 실패producer는 변경하지 않았다.

### 환경 변화와 남은 범위

개발 호스트는 san-Precision-5820-Tower/Python3.12.10이다. 지정 cluster UID/CA와 workstation1 UID/Ready/schedulable/cache를 재확인했다. 현재 노드 목록은 spark-6bd6/workstation1 외에 workstation2도 포함한다(UID `ac30ad63-82a6-4248-b35c-9f9a96446ba6`, AMD64, Ready). 새 노드의 GPU/네트워크/저장소 상세는 조사하지 않았으며 기존 노드의 GPU 상세도 이번에 재측정하지 않았다.

실제 network/node partition·독립 deadline·admission/writer fencing·운영 OIDC/inventory.review는 여전히 미검증/미구현이다. CPU backend inventory는 Job/Pod 대상이며 namespace 전체 Service 부재는 별도 철거 검사 근거다. 다음은 scope/attempt 사건 연결·조회/조사 경로다. scope Clear가 attempt Recovered나 자원 반환을 의미하게 바꾸지 않는다.

## v0.24 중앙 inventory scope 조사·권한 검토·agent 적용

G-02c를 별도 scope 모델·module/port/UoW·migration020·내구 scan/검토/receipt·API/client/CLI로 연결했다. project/agent/namespace UID를 고정하고 member 조회·policy_admin 검토·현재 agent 인증을 분리한다. 중앙 Clear는 해제 권한 확정이며 물리 적용/자원 반환을 의미하지 않는다. 과거 attempt 조사/Unknown/예약/Credit은 이 모듈로 해결 처리하지 않는다.

- 연속 scan seq·동일 body ACK, semantic digest·revision CAS, append-only request/decision/event와 관리자 감사 원자성을 구현했다. 동일 heartbeat는 event를 계속 만들지 않는다. 목록/이력은 bounded pagination이다.
- scan freshness와 pending review는 각각 중앙 기준60초다. 현재 관리자 활성/역할/revision을 재검사하므로 승인 뒤 철회·재활성화로 과거 요청이 되살아나지 않는다. 응답 유실 후 immutable Accepted를 재전송해도 현재 permit이 없으면 local gate를 열지 않는다.
- local opt-in을 먼저 내구 기록하고 중앙 binding을 등록한다. 중앙 관리에서는 local clear-quarantine이 거절된다. 기존 journal은 자동 전환하지 않는다. pending scan/decision·receipt·현재 오류를 보존한다.
- 최신 코드에서는 수신한 모든 명령 intent/Stop을 inventory·중앙 제어 요청 전에 처리한다. 새 create는 그 동안 permit=false이며 이후 refresh에서 현재 허가를 확인한다. 제어 API 장애가 Stop보다 먼저 대기하지 않는 순서도 검사했다.
- 대량 issue는 agent JSON60,000bytes/중앙200개로 제한하며 줄어든 증거는 incomplete로 전송한다. local 원시 목록을 빈 정상 목록으로 바꾸거나 자동 삭제하지 않는다.

### 검증 범위

새 검사32개는 권한/타 프로젝트·source/namespace·seq·stale 검토·동시 요청·감사 rollback·권한 철회/검토 만료·중앙 ACK 유실·로컬 receipt commit 실패·잘못된 receipt·용량·API/CLI·모드 전환·Stop 우선·DDP Credit 불변을 포함한다. PostgreSQL019→020 upgrade 조합1개도 추가해 전체509개가 수집된다.

**관련106개가104.58초에 통과했다.** 실제 loopback HTTP 서버·별도 CLI 프로세스의 bind/list/show/review/events와 agent HTTP receipt를 검증했다. local manage/status/clear 거절 CLI는 fixture Kubernetes adapter로 검사했다. DDP fixture의 scope 격리→문제 정리→검토/해제 전후 GPU2 예약·180,000μC hold·잔액·usage/원장/attempt 조사가 불변이며 workload는 Running을 유지했다. 별도 CPU fixture에서 중앙 gate가 신규 실행을 막고, 해제 후 실행하며 제어 API 장애 중 기존 Stop을 처리했다.

초기19개 실행의4실패는 시험용 관리자 subject/DB 오류 응답 기대값을 수정했다. 개발 중 schema 수정 전 코드를 이미 로드했던 실행도4건503 실패를 남겼고 최종 소스에서 관련106개를 다시 통과했다. 마지막 Stop 우선 순서 보강 전에 시작한 전체 검사는81개 통과 후 중단했다. 수정 전 실패/중단 기록과 최종 로그를 `.local/inventory-v024`에 보존한다. 서로 겹치는 검사를 합산하지 않는다.

전체 **509개가733.71초에 통과했다**(기존 Starlette httpx/AnyIO 경고2개). 이 실행 시작 뒤 추가한 중앙 응답 cluster/namespace/source pin 검사는 최종 소스의 관련78개를106.03초에 다시 통과했다. 전체509개는 이 마지막 guard 추가 전 실행이며 변경 경로는 최종78개로 검증했다. 두 결과는 겹치므로 합산하지 않는다. [검증 JSON](../evidence/inventory-control-2026-09-18.json)에 source/wheel/원시 로그 hash를 기록했다. ruff175파일·mypy126source·OpenAPI·문서 검사를 통과했다. 기존 API 경로와 schema는 의미상 변경0이며 새 경로7개·schema16개를 추가했다. 6wheel offline build 및 내부146개 source/SQL의 최종 디스크 일치, migration020 포함을 확인했다. migration001~019·SDK·고정 학습/Job/relay 총33개 파일이 기반 HEAD bytes와 같다. dependency/uv.lock 변경은 없다.

### 환경·보존·남은 수용

이번 Kubernetes 로그/자원은 fixture이며 실제 cluster 호출/CPU·GPU Job/클러스터 설치/새 영속 DB는0이다. 기한 경과는 임시 DB timestamp 증거 주입이며 실제 장시간 관측이 아니다. 과거10DB의 `pg_ctl status`가 모두3임을 재확인했고 열지 않았다. v0.20 실패producer5개와 과거 Unknown/회계 자료를 유지했다.

다음은 새 CPU 전용 scope에서 중앙 조사/검토·실제 실행/정산/정리를 연결한 여정이다. scope/attempt 사건의 명시적 연결·OIDC/독립 inventory.review 권한·물리 fencing/독립 deadline·운영 보관/부하/HA는 미완료다. 이번 scope 관리의 부분 증거로 원본 요구268행의 전체 수용을 선언하지 않는다.

## v0.23 수집기 만료·격리·보존/GC

G-03e의 고정 Pod 보고 경로를 중앙 schema019·로컬 내구 lifecycle·API/client/CLI·ETA·장애 복구까지 연결했다. 별도 retirement 모듈이 불변 요청/receipt·중앙 철회 원자성·seq/hash 검증을 담당한다. Complete와 Expired/Quarantined를 분리하며 중앙에서 확인하지 못한 backlog는 지우지 않는다. 수동 GC는 최소24시간·receipt·token 제거·pending0을 요구하고 unlink 전후 crash를 복구한다.

등록 ACK 유실은 원래 만료로 재생한다. 미등록 상태에서 만료된 보고자는 중앙 검증 후 만료·철회된 역사만 원자 기록하며 유효 credential을 새로 발급하지 않는다. Kubernetes 수집 실패나 신규 저장 한도 초과가 기존 producer의 중앙 retirement를 막지 않도록 경로를 분리했다. API는 소유 agent만 허용하며 비활성 agent·다른 agent·사용자/report credential을 거절한다.

| 검증 경계 | 근거 |
|---|---|
| 전달·권한·멱등성 | 만료/격리/정상 완료, hash/seq/ACK 위조 거절, 늦은 ingest/collection,8동시 요청의 중앙 효과1회 |
| 장애 내구성 | 중앙 commit/ACK 유실, transaction rollback, spool ACK 후 registry 실패, 잘못된 receipt, GC unlink 전/후 재시작·파일 교체 거절 |
| 업그레이드 | PostgreSQL014/016/017/018→019의 기존 이력 보존, SQLite 부분 ALTER 후 복구·기존 identity/token/seq/ACK 보존 |
| API/CLI | 실제 loopback HTTP 서버와 별도 CLI/collector OS 프로세스의 status→intent→중앙 retire→로컬 receipt/보존 |
| 실행·예산 독립 | Running GPU2 예약과180,000μC live hold·잔액·원장·사용 구간을 retirement 전후 비교해 불변 확인 |
| 저장 압박 | 신규 producer 생성 억제 중 기존 retirement 진행, 미확인 pending의 GC 거절 |

이번 Pod 로그는 fixture이며 Kubernetes에 요청하지 않았다. 만료·24시간 경과는 시각 주입이다. 실제 클러스터/GPU·장시간 retention·node partition 증거로 취급하지 않는다. 실제 cluster 호출/Job/설치·신규 영속 DB는0이다. 과거10DB는 `pg_ctl status`가 모두3임을 재확인했고 열지 않았다. v0.20 미완료 producer5개·과거 Unknown/Credit/회계 자료를 변경하지 않았다.

관련116개 회귀가310.05초에 통과했고, 추가 Credit 불변1개는6.17초에 통과했다. 최종 전체 **476개가 645.26초에 통과했다**(기존 경고2개: Starlette httpx/AnyIO). 최종 수집도476개다. [검증 JSON](../evidence/collector-retirement-2026-09-18.json)에 source·wheel·원시 검사 로그 hash를 기록했다. 중복 부분 검사를 합산하지 않는다. 개발 중 UTC timestamp hash 표기 차이를 발견해 hash 계산만 정규화했다. 초기 rollback 예외 기대/다른 agent fixture 범위/schema count/회계 column명·시각이 포함된 잔액 snapshot 비교 오류도 수정했다. 수정 전 전체 검사 두 개는 중단했고 최종 소스에서 단일 전체 회귀를 다시 실행했다. 초기 실패/중단 로그는 `.local/collector-v023`에 보존한다.

정적 검사: ruff167파일·mypy119source·OpenAPI snapshot, 원본11hash·요구268행·문서 링크/fence, git diff whitespace. 6wheel을 offline build했으며 내부138개 source/SQL 항목이 최종 디스크와 일치한다. migration019 포함을 확인했다. migration001~018·SDK·고정 학습/Job/relay 총32개 파일이 기반 HEAD bytes와 같다. dependency/uv.lock 변경은 없다. 전용 collector SA/RBAC·mandatory 보고·운영 retention/부하·물리 deadline은 미완료다.

## v0.22 agent 장애 경계·orphan 격리

- 같은 poll의 모든 명령 intent를 외부 변경 전에 내구화해 Stop tombstone을 우선 적용한다. Job GET/POST/relist 뒤 시간을 재검사하고 늦은 UID 회수 시 원래 시간 제한 내에서 정지를 요청한다. create는 한 번만 시도하며 부재를 반환 증거로 취급하지 않는다.
- backend 관측 오류를 attempt별 고정 code로 보존하고 다른 attempt refresh를 계속한다. 중앙 timeout/reset도 daemon을 종료하지 않고 local refresh·spool 보존으로 이어진다. command identity 오류·SQLite 실패·SpoolFull은 삼키지 않는다.
- bounded Job/Pod/DDP Service inventory·durable Unknown/Quarantined gate·local status/inventory/clear-quarantine CLI를 추가했다. 미등록 owner·UID/spec 충돌·Job/Pod/Service 누락·반환 뒤 새 Pod를 식별한다. 해제는 검토 digest+이유+새 전체 문제0 scan을 요구한다. quarantine 동안 기존 정지/종료 관측을 계속한다.
- DDP Service POST 유실 뒤 취소만으로 조기 반환하던 경로를 수정했다. Service UID 회수·모든 rank 반환 후에 정리하며 모호한 POST를 재전송하지 않는다.
- [새 장애 검사](../../tests/test_failure_boundaries.py)35개를 추가했다. 초기25개3.80초, Credit·bounded list 포함28개7.86초, CLI와 검토 보존 포함대상83개64.39초를 거쳐 최종 **관련89개72.10초**를 통과했다. 최종35개는 checkpoint v3/v4/v5 inventory 호환3개와 명세/누락 Pod 검사를 포함한다. 같은 검사의 중복 실행을 합산하지 않는다.
- 임시 PostgreSQL 통합에서 DDP quarantine+API 장애+Stop 중 GPU2 예약·Credit hold·원장0을 유지했다. 양rank 실제 terminal fixture 후2,000μC 정산·원장2행·hold Released/예약0, 별도 orphan quarantine 유지다. 실제 클러스터 원장 시험으로 표현하지 않는다.

### 실제 시험과 보존

14:51:05.838Z~14:51:33.553Z의 새 namespace `gpu-platform-dev-p-fault-v022`에서 CPU Job2개+suspended orphan1개, GPU0, 자동retry0. scope quota는500m/512Mi/Pod2/Job2/GPU0이다. 실행은 순서대로 진행했고 orphan은 Pod를 만들지 않았다. 기존 Python image가 현재 캐시에 없다는 bootstrap 전 검사를 실패로 기록하고, 확인된 NGC25.09 AMD64 digest의 Python sleep만 실행했다. 최초 검사 실패 때 원격 자원 생성0이며 image pull/설치나 GPU Job은 없었다.

| 실제 경계 | 결과 |
|---|---|
| orphan | 전체 namespace 목록에서 발견, 정상 grant의 새 create0; 시험 harness가 자기 suspended Job을 UID로 삭제한 뒤에도 latch 유지; 검토해제 성공 |
| POST 유실·Kubernetes 요청 단절 | 실제 create commit 후 응답 유실, Stop tombstone/반환false 유지, journal 재시작 후 같은 Job UID, POST1회, 실제 terminal 확보 |
| 중앙 요청 장애 | local deadline/Stop·terminal 관측, 관측 spool33개 보존, TimedOut/ReleaseVerified |
| 자원 | 실제 CPU 할당8초+10초, 총4,500,000 millicore-ms, GPU-ms0; 중앙 DB/Credit 계상0 |
| 정리 | 두 실행Job/Pod+suspended Job·bootstrap10개 삭제, namespace/cluster RBAC 부재, 실행SA200→401·execution.token 제거 |
| 역사 보존 | 영속DB 새생성0, 과거10DB 미개방·중지, 과거 Unknown/원장·v0.20 실패producer 그대로 |

장애는 agent 요청 wrapper에 주입했다. 실제 물리 network/node partition이나 중앙 API 프로세스 장애 시험이 아니다. 5초 grant는 종료 정리를 포함해 실제10초 할당됐으므로 독립 물리 deadline·Credit hard ceiling의 증거가 아니다. node/cluster 공용 설정·DNS·다른 workload는 변경하지 않았다. 원시 증거/journal은 `.local/fault-v022`에 남기고, 공유 JSON에는 credential bytes를 넣지 않았다.

실측 후 최종 코드 검토에서 local 해제 review를 후속 scan에도 유지하고, 누락 Pod/명세 검증을 강화했다. 이 추가분은 최종89개 자동 검사로 검증했고 실제 Job을 반복 실행하지 않았다. 실제 시험의 고정 CPU manifest와 프로그램은 변하지 않았다.

### 최종 검사

**전체433개 회귀가580.17초에 통과했다.** 이 실행 시작 뒤 추가한 CLI/검토 보존·누락/위조·checkpoint 호환7개를 포함해 현재440개가 수집된다. 최종 source에서 관련89개를72.10초에 다시 통과했다. 전체433개는 최종 보강 전 실행이며 변경 경로는 최종89개로 재검증했다. 두 결과는 겹치므로522개로 합산하지 않는다. 경고2개는 기존 Starlette httpx/AnyIO다. API/OpenAPI·schema018·dependency/uv.lock·기존 template/SDK는 변경하지 않았다. ruff164파일·mypy117source·OpenAPI·원본11hash·요구268행을 검사했다. migration18개와 embedded/SDK 등28개 파일이 HEAD 바이트와 동일하다. 6wheel을 offline build했고 wheel 내부135개 source/SQL 항목이 최종 파일과 같다. 실제 두 CPU manifest도 최종 생성 명세와 같으며 spool33개를 보존했다. 실제 증거 JSON에 원시파일/검사로그10개 hash를 기록했다.

## v0.21 연결 지연 진단·새 버전·실제 checkpoint 보고 통합

- 별도 GPU0 3Job씩 두namespace에서 headless와ClusterIP를 대조했다. headless첫NXDOMAIN14:06:20.304Z→endpoint관측24.797Z→정상DNS50.508Z. 양DNS Pod의 음수응답TTL 감소와 ttl/cache30설정을 보존했다. 주소게시뒤약26초의 지연을 재현했지만 과거모든실패 원인으로 단정하지 않는다.
- ClusterIP는 양node 시스템resolver100/100 성공, 직접DNS299/300성공·1건500msUDPtimeout, TCP95/100성공(처음endpoint준비전5건실패)이다. 직접UDPtimeout때도 ServiceDNS/resolver/TCP는 성공했다. 별도운영가용성수용/네트워크무손실로 계산하지 않는다. 공용DNS/노드/TTL변경은없다.
- templatev5와 nullable agent `rendezvous_profile`, migration018을 추가했다. admission·Authorize·journal·group pin·독립observer가 같은profile을 확인하고 legacyagent·downgrade·잘못된IP/Service를 거절한다. v1~v4 program/SDK/migration001~017보존, v5 training/reportbytes·rankJobhash는 같은입력v4와 동일하다. 네트워크profile을 보고profile과 별도로 유지했다.
- 새검사3개와 기존 v4/v5 보고10조합·observer1조합·017upgrade1조합을 포함해 현재405개다. 관련118개가149.28초에 통과했다. 전체 **405 passed, 경고2,542.63초**로 통과했다. 관련118개는부분집합이며합산하지않는다. 초기변경 중 정적검사에서 Service검증 helper의변수참조 오류를 찾았고 중단된대상검사는3passed/5error였다. 수정뒤 중앙명령테이블의workload_id가 아닌 attempt연결을 사용해야 하는 오류가13passed/29error에서 확인돼 수정했다. 실패를보존하고 최종118개에서 재검증했다.
- 실제새DB018/새scope에서 **baseline→save→restore 3group/6GPU Job, retry0**이 모두Succeeded/ReleaseVerified다. 두아키텍처의model/momentum/lr오차1e-6·CPU/CUDA/Python RNG정확일치·schedulerstep6을 확인했다.

| 실제실행 | GPU-ms/μC | elapsed ms | 초기hold μC | 실제보고 |
|---|---:|---:|---:|---:|
| baseline6step | 58000 | 30000 | 180000 | 14 |
| save2step | 41000 | 21000 | 180000 | 6 |
| restore2→6step | 49000 | 26000 | 138000 | 10 |

- source21초→child39초 한도, child사용26초/잔여13초. 부모/자식lineage원래60초·실사용47초·Charge90,000μC, 별도baseline포함총148,000μC/원장6행/잔여852,000μC. 모든hold/예약Released·대조consistent·provisional0.
- restore중API/worker단절→offline4건, 중앙commit직후collector exit73→새process재전송. 실제30보고의seq중복없음·producer6철회·localtoken0. CLIprogress/history/양방향lineage·복원baseline2/이번수행4·시간/Credit합계를 실제여정에서검증했다. 이번ETA실측은null/이유만관측했으며 양수ETA정확도는아직미검증이다.
- GPU0저장소4Job과artifact4Job(추출2·manifest전crash/누락거절2), 각rank11,805bytes/SHA256/fsync/re-mount를검증했다. 전용14Job/Pod·3Service·bootstrap17개와PVC/PV/Longhornvolume2·StorageClass1·RBAC를정리했다. DNSscope6Job/2namespace도정리했다. 양SA200→401·GPUcomputeprocess0·전체10DB중지·과거9DB미개방.
- ruff161파일·mypy116source·OpenAPI·6wheel offline build·원본11hash·요구268행을확인했다. 기존program/SDK/migration24파일의HEAD바이트일치, wheel내134항목과disk일치·실제6rank program일치·증거/검사로그19개raw hash·credential미포함도확인했다. 외부dependency/uv.lock변경없음. capability는 `experimental-ddp-template-v5-clusterip-tested`로표시한다. v4의실패와591,000μC는그대로보존했다.

## v0.20 checkpoint 보고·복원 진행률·부모/자식 조회

- 전체 **388 passed /경고2 /500.77초**. 이후 부분 SQLite schema 전환과 실측도구의 과거 backlog 격리 시험을 추가해 현재390개 수집이다. 최종 checkpoint보고·도구·API25개가42.87초에 통과했다. 중간107개,45개,16개 등 겹치는 시험을 합산하지 않는다. 첫 새 wire검사9pass/3fail은 기존 v2 parser가 v4 marker를 무시하는 올바른 동작을 예외로 기대한 시험 오류였고 기대값을 수정했다.
- 새 migration017과 immutable progress_contract, agent v2 reporting profile·v4 고정 프로그램·stdlib hook·typed progress/ETA·읽기 전용 lineage port/adapter/API/client/CLI를 추가했다. 중앙 baseline/profile/seq 거절, save2/6 Complete, restore수행량/부족표본/null, ACL·회계불변·Unknown·ACK유실/재전송·016 populated history upgrade를 검증했다. 기존001~016·v1~v3 프로그램은 변경하지 않았다.
- SQLite ALTER 중단 때 기존 column 하나만 추가된 DB를 복구하도록 column별 전환을 분리했다. backlog/identity 보존 검사가 통과했다. 자동 실패producer 정리 기능은 아직 없다.
- 새 실측도구는 실행 agent를 collector/API 장애 시험과 독립된 daemon으로 실행한다. 중앙Pod pin 이전 등록 경합은 재시도하며 과거 실패attempt의 backlog를 새stage outage 조건에서 제외한다. 마지막 이력 격리 수정은 자동검사 통과, 이후 실제 통합 재검증은 남았다.

| 실행 원시 파일 | 결과 | GPU-ms/μC | elapsed ms |
|---|---|---:|---:|
| baseline-result | Succeeded | 57000 | 30000 |
| save-result | Succeeded·Complete | 40000 | 21000 |
| restore-result | TimedOut·CUDA 수치 일치 | 51000 | 26000 |
| retry1-baseline-result | Cancelled·StartWindowExpired | 130000 | 66000 |
| retry2-baseline-result | Succeeded | 55000 | 28000 |
| retry2-save-result | Succeeded·Complete | 41000 | 21000 |
| retry2-restore-result | TimedOut·DNS 오류 | 87000 | 45000 |
| retry3-save-result | TimedOut·DNS 지연 뒤 불완전 commit | 130000 | 66000 |

- 최초 restore는 양rank start2→end6, RNG draw정확일치·model/momentum/lr오차1e-6 이내였다. 실제보고10건/2철회도 남았다. 그러나 collector outage 동안 직렬 도구가 실행 polling을 정지해 중앙timeout이 먼저 처리됐다. raw TimedOut을 보존한다. 독립daemon 변경 뒤 성공적인 restore+outage 전체 여정은 아직 없으므로 G-03d를 완료로 판정하지 않는다.
- retry1은 등록 경합의CLI2를 도구가 즉시실패로 처리해 실행관찰을 끊었다. 기존attempt를 재개했지만 startwindow가 만료됐다. 실패/130,000μC를 보존했다. retry2 restore는 rendezvous 이름 해석 오류·TCPStore timeout이었고 retry3 save는 초기 DNS 오류 후 collective/state-ready에 약39/50초가 걸렸다. 정확한 DNS 원인은 미확정이며 같은조건 GPU재시도를 더 하지 않았다.
- 총8group/16GPU Job·원장16행,591,000GPU-ms=591,000μC, 잔여409,000μC. 각실행 원래상한60초 또는 source잔여39초를 유지했다. 초기restore hold138,000→51,000 Released. 모든hold/예약Released·각대조consistent. 준비·실패·초과관측 비용을 삭제하지 않았다.
- 중앙 실제보고55건,producer14개 중11철회. local16행 중11Complete/5미완료를 보존했다. 마지막 중앙credential 모두만료/철회 확인 후 localtoken5개만 제거했다. 실제 positive ETA 표본은 일반정확도 검증이 아니다.
- GPU0 Job10개(저장소4·두source 양rank추출4·manifest전crash/검사2), Complete source각shard11,805bytes/SHA256·실제 artifact보관, shard공개 후exit73→새Pod manifest누락거절. collector crash와 별도의 저장소 시험이다.
- 26Job/Pod·8Service·준비17개, PVC/PV/Longhornvolume각2·StorageClass1·전용RBAC를 정리했다. 양SA200→401·localcluster token삭제·GPUcomputeprocess0·9DB중지. 과거8DB는 열지 않았고 Unknown250m/256Mi·Open조사/rev2 이력도 유지했다.
- 최종 ruff158파일·mypy116source·OpenAPI·6wheel offline build·원본11hash/요구268행/문서검사 통과. wheel내133 source 항목과 disk가 같고 실제8group/16rank command가 최종v4 generator와 일치한다. 기존프로그램/SDK/migration21파일은 HEAD와 바이트 동일, 공유증거20개 raw hash와 credential 미포함 검사도 통과했다. 외부의존성/uv.lock 변경 없음. `checkpoint_reporting`은 live-acceptance-pending으로 명시한다. 범용학습/추론/사용자kubeconfig/운영수용은 별도 gate다.

## v0.19 저장소·전체 rank checkpoint·새 실행 복원

- 전체 회귀 **370 passed, 경고2,481.81초**. 이후 추가한 v3 독립 group observer 시험1개도 통과했다(5.14초). 현재 수집 가능한 전체는371개(기존344+checkpoint27)이며, 371개를 한 번에 실행했다는 뜻은 아니다. 최종 capability와 고정 프로그램 변경을 포함한 checkpoint·경계 검사31개도40.30초에 통과했다. 중복 시험 수는 합산하지 않는다.
- 최초 checkpoint/DDP/group/Pod 묶음은96 passed/1 failed였다. 신규 rollback 시험이 실제 `control.audit` 대신 존재하지 않는 `control.audit_events`를 참조한 fixture 오류를 수정했다. 이후 checkpoint/TLS/경계28개, API/upgrade13개가 통과했고 최종 전체370개에서도 통과했다.
- migration016·checkpoint module/port/PostgreSQL/UoW·typed API·Python client/CLI·독립 receipt collector·stdlib checkpoint SDK·별도 templatev3를 추가했다. 001~015 checksum과 v1/v2 명세를 보존한다. server→workspace SDK 의존성만 추가했으며 외부 dependency 버전은 변경하지 않았다.
- checkpoint 시험27개는 immutable shard/manifest·최대크기/path/symlink/교체/누락, 별도 collector의 Pod/PVC/PV pin·journal 불변, 중앙 all-rank pin/receipt/Complete 충돌, 객체 ACL·revision·사용자 credential 거절·감사 실패 rollback, 4동시 resume 중1개 성공, 잔여시간0 거절, 실제 로컬 process crash와 v3 독립 observer의 서명/명세 재구성을 확인한다.
- 기존 Longhorn CSI를 읽기 전용으로 조사했다. NFS 경고가 있어 RWX를 가정하지 않았다. 시험 전용 StorageClass(replica2)·rank별1Gi RWO PVC2개에서 GPU0 Job4개로 fsync/배타적 공개/새 Pod 재마운트를 확인했다. 기존 StorageClass/호스트 패키지/드라이버는 변경하지 않았다.
- 첫 실제 baseline은 **TimedOut**으로 끝났다. Pod 두 개의 exit0와 GPU할당 elapsed62초를 기록했지만 당시 학습 로그를 얻지 못해 지연 원인을 확정할 수 없다. 실패를 성공으로 바꾸지 않고122,000GPU-ms/μC·원장2행을 정산했다. 단계별 timing과 bounded 실시간 로그 수집을 추가한 다음, 동일60초 상한에서 새baseline/save/restore를 수행했다. CUDA warmup을 원인으로 단정하지 않는다.
- 성공한3group은 baseline6step, save2step, derived restore2→6step이다. 실제 model/optimizer momentum/scheduler·Python/CPU/CUDA RNG state를 보존했다. 양rank RNG draw는 정확히 일치하고 model/momentum/lr는1e-6 이내, scheduler step6과 최종 weight 합의가 확인됐다. 원본workload/attempt를 변경하지 않고 새ID를 만들었다. 동일resume key는 같은 자식을 반환했다.

| 실제 실행 | 결과 | GPU-ms/μC | elapsed ms | 초기 hold μC |
|---|---|---:|---:|---:|
| 최초 baseline | TimedOut·반환 확인·실패 보존 | 122000 | 62000 | 180000 |
| 새 baseline6step | Succeeded | 31000 | 16000 | 180000 |
| save2step | Succeeded·Complete | 34000 | 18000 | 180000 |
| restore2→6step | Succeeded·42초 한도 | 30000 | 16000 | 144000 |

- 총4group/8 GPU Job·원장8행,217,000GPU-ms=217,000μC, 지급1,000,000 중잔여783,000μC다. 모든holdReleased·provisional/reservation0·대조consistent. 원본18초를 빼 재개42초로 제한했고 새hold는(42+30)초×2GPU×1μC/GPU-ms다. 복원 준비 비용도 포함하며 이전 원장을 바꾸지 않는다.
- 추가 GPU0 Job4개로 양 shard(각11,805bytes)를 원본 PVC에서 검증·로컬 추출하고, 별도 UUID 경로에서 shard 공개 후 **os._exit(73)**·새Pod의 manifest 누락 거절을 확인했다. 총GPU0 저장소/아티팩트Job8개다. private `.local/checkpoint-v019/artifacts`에 실제 shard/manifest를 보관하고 tracked 증거에는 크기/hash만 담았다.
- 실행/observer RBAC16검사, GPU/저장소Job16개·Pod16개·groupService4개와 준비17개(PVC2/StorageClass1 포함)를 UID 조건으로 정리했다. PV2개·Longhornvolume2개도 사라졌고, 양SA200→401·로컬cluster token삭제·양GPUcomputeprocess0을 확인했다. 새DB016과 과거7DB 모두중지, 과거DB는 열지 않았다. CPU Unknown250m/256Mi·Open/revision2·과거 원장은 유지한다.
- ruff152파일·mypy113 source·OpenAPI·원본11 checksum/요구268행/문서 링크·6 wheel을 검증했다. 최종 package source와 성공한 실제3group/6rank의 고정 checkpoint command가 일치한다. `--no-build-isolation`로 재빌드했을 때 개발 venv에 hatchling이 없어 실패했으며, 해당 옵션을 제거한 기존 offline 격리 빌드에서6개 모두 통과했다. dependency 추가 설치는 하지 않았다. 기존 Starlette httpx/AnyIO deprecation 경고2개는 남아 있다.

`checkpoint_restore=experimental-ddp-template-v3-rank-pvc-tested`. 범용학습·추론·강제보고·독립deadline capability는 그대로다. v3는 v2 진행률4frame protocol을 사용하지 않으므로 해당 실행의 실시간 진척/ETA는 미지원이다. 다음 묶음은 G-03d 보고·복원 baseline·lineage 조회 통합이며 [인계](status.md)에 검증 기준을 남긴다. fsync/프로세스 crash 증거를 전원 장애/Longhorn DR 수용으로 확대하지 않는다.

## v0.18 실제 Pod SDK·별도 collector·단절 복구

- 최종 전체 회귀 **344 passed, 경고2,412.09초**. v0.17의310개에 새34개를 더한 전체를 실행했다. 새20개 Pod 수집기 시험·13개 v2 독립 observer 조합·1개 populated014→015 upgrade 검사를 포함한다. 기존 TLS 시험에도 로그 경계 검사를 추가했다. 중간 전체327개(410.07초)와 대상71개/17개/50개는 겹치는 집합으로 합산하지 않는다.
- 최초 새 수집기 검사는15 passed/2 failed였다. 테스트 Http 도우미가 빈 `{}` POST를 GET으로 보내 revoke endpoint가405였다. `body is not None` 판별로 수정 후17개 통과했다. 실제 전송기는 처음부터 빈 JSON POST를 지원했다.
- 실제 정상 여정에서 먼저 완료한 rank1의 정상 credential 철회가 rank0의 불충분 표본 ETA 사유를 덮는 현상을 발견했다. Complete peer를 제외하도록 수정하고 별도 회귀를 추가했다. 원시 live 결과를 소급 수정하지 않았다. 양수 ETA 오차는 이 짧은3step 실측으로 수용하지 않는다.
- `tests/test_pod_reports.py`: 실제 SDK wire→별도 spool→중앙API, ACK 유실/재시작/철회, 로그503/Pod 교체/owner/node/env/scope/seq/truncation/capacity, 실행 journal 바이트 불변·원장 불변, terminal backlog, 서버 fixed-profile, ACL/상태 replay, v1 manifest 유지. `test_group_recovery.py`는 v1/v2 각각 독립 observer의 신원/범위/교체 거절을 검증한다. HTTPS transport는 실제 TLS에서 로그 경계256KiB·다른namespace·query 주입을 거절한다.
- migration015와 typed source/collection/revocation API, 별도 collector entrypoint·SDK wire를 추가했다. 001~014와 기존 v1 command/manifest를 보존했다. populated014 producer/history의015 전환과 반복 migration 보존 검사를 추가했다. 과거 실측 DB는 열지 않았다.
- ruff140파일, mypy103 source, OpenAPI snapshot, 원본11 checksum·요구268행·문서 링크, 6 wheel offline build 및 collector entrypoint/SDK/migration 포함을 확인했다. wheel에 포함된 SDK source가 두 live 실행의 command source와 일치한다. 외부 의존성/uv.lock 변경은 없다. 기존 Starlette httpx/AnyIO deprecation 경고2개는 남아 있다.
- `scripts/validate_pod_reports_live.py`: 실제 API/worker/CLI/agent/collector 별도 프로세스, 두 node·두 아키텍처에서 templatev2 정상1회와 API/worker 단절·collector crash1회를 실행했다. 각8건·총16건은 실제 CUDA optimizer step의 Pod 보고다. 두 번째 여정에서 offline backlog3건, 중앙commit 뒤exit73, 새 collector 재전송 후 중앙8건/producer2 철회·tokenNULL을 확인했다.
- 실제4 GPU Job의 raw ledger4행: 각62,000GPU-ms/elapsed32,000ms, 합124,000GPU-ms=124,000μC. 새 지급1,000,000 중잔여876,000μC, 모든holdReleased·대조consistent. 로그 보고가 원시GPU 시간이나 Credit 금액을 바꾸지 않는다.
- namespace `gpu-platform-dev-p-ddp-v018`, bootstrap14개·Job4/Pod4/Service2 정리, RBAC16검사, 양SA200→401·local cluster token삭제, report token4개NULL, 양GPUcomputeprocess0. 새DB015 및 과거6 DB는 모두중지. 과거Unknown250m/256Mi·Open조사/원장은 보존했다.

| 요구 연결 | 부분 증거 | 남은 범위 |
|---|---|---|
| FR-20/23/29/35, AT-03/07/32 | 실제 Pod 고정 SDK hook·source pin·단절 재전송·두 node CUDA | 범용 학습/template·로그 회전 무손실 |
| FR-30/31/32/34, AT-07/13/51 | 수집 상태/실행 상태 분리, scoped credential 회수, API/CLI·phase ETA/null | mandatory 보고·idle 정책·양수 ETA 정확도·checkpoint |
| FR-07/14/15, UR-02 | 새 두 group quota/Credit/실측 allocation 대조·정리 | 독립deadline·partition·물리 ceiling·운영수용 |

`pod_report_delivery=experimental-ddp-template-v2-pod-log-tested`이며 범용 `report_delivery=false`다. 다음 연결 묶음은 G-03c 저장소 실측·완전 checkpoint·새 attempt restore/Credit 귀속이며 [인계](status.md)에 재개 기준을 남겼다.

## v0.17 전체 rank 독립 복구·로컬 SDK 보고·ETA

- 최종 전체 회귀: **310 passed, 2 warnings, 363.13초**. 이전263개에 새47개를 추가한310개 전체를 실행했다. 중간 통합78개, 추가 권한/교체 시험 및 Credit CLI 재검증48개는 통과했으며 겹치는 시험을 합산하지 않는다.
- 최초 전체 회귀는296 passed /1 failed /경고2 /354.98초였다. 기존 Credit CLI 시험의 worker subprocess가 exit1을 반환했지만 당시 helper가 stderr를 assertion에 표시하지 않아 원인을 단정할 수 없다. 해당 시험 포함48개 재검증은83.50초에 통과했다. 실패 시 stderr를 출력하도록 helper를 보완했으며 최종 전체310개 실행에서 해당 시험도 통과했다. 최초 exit1의 구체 원인은 미확정이다. 실패 이력을 성공으로 바꾸거나 시간 한도를 늘리지 않았다.
- ruff135파일·mypy100 source(check_untyped_defs), OpenAPI snapshot, 원본11 checksum·요구268행·문서 링크,6 wheel offline build 및 새 migration/observer/relay/SDK 파일 포함 여부 검사 통과. agent→workspace SDK 의존성만 추가해 lock을 갱신했으며 외부 dependency 버전 변경은 없다. 기존 Starlette httpx/AnyIO deprecation 경고2개는 남아 있다.
- 새013/014 migration.001~012와 기존 CPU/GPU/DDP manifest/hash를 유지했다. 모듈 경계(application→reporting port→PostgreSQL, transport schema), agent/SDK 독립 패키징을 유지한다.
- [전체 rank 복구 시험](../../tests/test_group_recovery.py)18개: 양쪽 종료, 하나 실행 중, 누락/교체 Job·Pod, Service UID/spec, node Ready, image, scope, 실행SA, 만료, 단일rank 서명/version downgrade 거절; API 승인·중복 ledger 방지. 기존 단일 노드/서명 철회/동시 승인·rollback 시험도 유지한다.
- [보고 시험](../../tests/test_progress_reporting.py)29개: ACK 유실·SDK 재시작,8동시 중복전송1효과, content 충돌·역행·phase/시각/seq/scope/credential 거절, 계층 회계와 독립, rank0 집계·미등록rank 표시·page, ETA/stale/unknown, spool 상한/잘못된ACK, producer Pod/boot 고정, 기존 group pin 교체 거절, 외부 origin 거절.
- [실제 harness](../../scripts/validate_ddp_live.py)의 recovery 경로와 [로컬 report probe](../../scripts/report_probe.py)를 새 namespace/DB/단기 SA에서 실행했다. 양 rank 실제 CUDA/collective, 실행 agent 비활성화 후 독립 observer process와 별도 승인으로2개 종료 구간을 복구했다. 원시GPU50,000ms=Credit50,000μC, elapsed26,000ms, holdReleased/대조consistent/잔여950,000μC다.
- 보고 probe는 실제 Pod UID에 고정했지만 **값은 개발 호스트의 합성 SDK 이벤트4건**이다. 학습 Pod hook 수용을 주장하지 않는다. 첫 ACK 유실 후 재전송3건,CLI/history,3표본 phase ETA13초,새phase/total미상 null을 검증했다.
- execution/observer RBAC16검사,Job2/Pod2/Service1와 bootstrap14개 제거,양 SA200→401·로컬 cluster/report token·서명키 제거,양 GPUprocess0. 새DB014와 과거5DB(011×4,012×1)는 모두중지. 과거CPU Unknown250m/256Mi는 열거나 변경하지 않았다.

| 요구 묶음 | 이번 부분 검증 | 아직 미검증/미구현 |
|---|---|---|
| FR-14·25·26 / NFR-13 / AT-08·17·54 | 전체 rank 보존 terminal 증거·별도 서명/승인·원자 사용량/Credit/반환 | node/API partition·orphan/late create·독립 deadline·일반 재시도 |
| FR-29·31·34·45 / AT-07·17 | scoped 보고 token·내구 spool·멱등 ACK·phase ETA/API/CLI | 실제 Pod hook·미보고/collector 장애 구분·ETA 오차 수용·통합 timeline |
| FR-30·32·37·47 / AT-51·55 | 이번 완료 범위로 계산하지 않음 | 강제 보고·idle 정책·통합 logs/artifact·알림·대량 부하 |

`report_delivery=false`를 유지하고 local report_relay/progress_query/phase_eta를 구분했다. 전체 rank 서명 복구도 고정2node·보존된 identity/종료 증거에 한정한다. 범용 학습·checkpoint·serving·사용자 kubeconfig·OIDC/운영 배포는 남아 있다.

## v0.16 실제 혼합 아키텍처 DDP·Credit

- 전체 회귀 **262 passed,2 warnings,296.30초**. 이후 추가한 실제 NCCL stdout 혼합 회귀 및 최종 epochs 입력 거부를 포함해 대상 시험 **24 passed,2 warnings,19.42초**를 별도로 통과했다. 현재 수집 가능한 시험은 **263개**다. 대상24개에는 전체 회귀와 겹치는23개가 있으므로286개로 합산하지 않는다. 앞선 통합68개·초기 전체261개 통과도 수행했지만 최종 수를 부풀리지 않는다.
- ruff122파일, mypy90 source(check_untyped_defs), OpenAPI snapshot, 원본11 checksum·268요구 행·문서 링크 검사,6개 wheel offline build 통과. lock/dependency 변경 없음. 두 경고는 기존 Starlette httpx/AnyIO deprecation이다.
- [DDP adapter](../../packages/agent/src/gpu_platform_agent/ddp_jobs.py), [고정 CUDA 프로그램](../../packages/agent/src/gpu_platform_agent/ddp_training.py), [공통 profile catalog](../../packages/server/src/gpu_platform/domain/profiles.py), [migration012](../../packages/server/src/gpu_platform/adapters/postgres/migrations/012_ddp_profile.sql), [회귀23개](../../tests/test_ddp_jobs.py), [실제 로그 회귀1개](../../tests/test_live_evidence.py)를 추가했다. CPU/GPU의 기존 manifest/hash와001~011을 보존했다.
- [실제 도구](../../scripts/validate_ddp_live.py)는 새 DB/API/worker/CLI/agent OS process를 연결한다. 제한 SA·고정 node/namespace/image identity, 실제 Job POST 직후 exit73, Running rank1 Pod만 UID 조건으로 삭제, 전체 종료·Credit/원장·cleanup을 대조했다.
- [실제 증거 JSON](../evidence/ddp-cluster-2026-09-17.json):5 group/10 GPU Job, 실제 CUDA gradient·weight/all_gather 일치, 취소·부분 실패·동일UID재시작, 최종 NCCL Socket send/receive. 합산203,000GPU-ms=203,000μC. raw ledger10행, 초기 hold180,000μC/group, 최종전부Released, 지급1,000,000 중 잔여797,000μC.
- GPU0 준비 Job은4개(최초tempfile실패2·bounded tmp성공2). 학습 정상 cleanup 확인의 forbidden Service list와 NCCL/Python stdout 혼합은 같은 완료 작업의 증거/정산을 보존하며 수정했다. 새로운 학습으로 기존 실패를 덮지 않았다.
- 시험namespace/bootstrap10개/Job·Pod·Service 정리, 실행 SA token200→401 및 로컬token삭제, 양GPU computeprocess0 확인. 새DB012/API/worker/agent 중지. 과거4 DB011·CPU Unknown250m/256Mi를 이번에 열거나 변경하지 않았다.

| 요구/티켓 | 이번 부분 증거 | 남은 조건 |
|---|---|---|
| FR-20~23 / AT-03~04 / G-02a | 서로 다른 node UID의 TITAN RTX+GB10 CUDA DDP3step·collective·전체종료, rank1 실패 시 peer Stop | 일반 template·data·gang/readiness API·성능/topology 확장 |
| FR-07/14/15/46, UR-02 | 2GPU 원자 quota+hold, 공유 physical bucket, rank GPU시간 합/elapsed 합집합, 실제 Credit대조 | period 정책 전체·분리 device 가격·독립 deadline·물리 ceiling |
| FR-26 / T-07~10 | 실제 agent/worker process 재시작 동일UID, 누락/교체증거·중간저장crash 로컬 회귀 | node/API partition·전체 rank 독립 서명복구·checkpoint 재개 |
| FR-34/35 | API/CLI 제출/취소/조회, 고정 node/arch/image/프로그램·digest·로그 증거 | OIDC·사용자 runtime catalog·통합 사용자로그/API |

범용 multi_node_training/serving/cluster_access/offline_deadline capability를 올리지 않았다. `ddp_job_adapter`만 experimental-two-node-ddp-tested다. 기존 single-node 독립 observer는 DDP challenge를 거절하며 한 rank 증거로2GPU를 반환하지 않는다.

## v0.15 실제 GPU 통합과 회귀

- 전체 **239 passed, 경고2개,287.49초**. Quantity 동등표기·초과/추가 장치 거절·기존 security 비교 유지, hold0/20 strict검사·CPU거절·hash/journal 고정 등23개를 추가했다.
- ruff116파일, mypy87 source(check_untyped_defs), OpenAPI 일치, 원본11 checksum/요구268행/문서 링크,6개 workspace wheel offline build 통과. 기존 의존성/uv.lock 변경 없음.
- 지정 workstation1/TITAN RTX에서8 GPU Job(최초 결함 복구와 주입 전제 오류 재개 포함), 합계53,000GPU-ms/53,000μC. 별도 API/worker/CLI/agent OS 프로세스, 실제 POST 뒤 agent os._exit(73), UID조건 Pod DELETE, 독립 observer 프로세스·서명·별도 관리자 승인을 검증했다.
- 최초 CUDA는성공했으나 `1000m/2048Mi`와 `1/2Gi` 문자열 비교 때문에 agent가 증거를 거절했다. 정확한 유리수 Quantity 비교로 수정했고 기존 Job/저널을 보존해 재처리했다. 시작창 만료 Cancelled로 정산한 이력을 숨기지 않았다.
- 빠른 취소는컨테이너자연완료와 경합하여 별도의20초 대기 profile로 실행 중 취소exit137을 검증했다. 플랫폼Running/PodPending 차이로 첫 실패 주입은미실행이며 기존 Job을 정상 정산한 뒤 새 Pod에서 실제Failed 시험을 통과했다.
- execution/observer RBAC24검사와 actualSecrets403, GPU2 quota/privileged PSA server dry-run403. NetworkPolicy data-plane은미검증이다.
- 두 namespace/26개 준비 자원·모든 Job/Pod 정리,4개 SA 인증200→401, 해당 로컬 token·서명 개인키 삭제. 실제GPU image cache는 유지한다. 두 새DB/저널을 보존하고 모든 로컬프로세스를 중지했다. 과거두DB/Unknown 예약을 변경하지 않았다.

[실제 GPU 증거 JSON](../evidence/gpu-cluster-2026-09-17.json)과 [재현 harness](../../scripts/validate_gpu_live.py)를 제공한다. pytest는 GPU를 실행하지 않으며 실제 cluster 시험은 명시적 별도 경로다. 다음 G-02 입력·수용 기준은 [인계](status.md)에 기록한다.

## v0.14 연결 구현 검증

| 검사 | 결과와 범위 |
|---|---|
| 전체 회귀 | **216 passed, 2 dependency deprecation warnings, 281.64초**. 기존169개+새47개. Starlette TestClient의 httpx/AnyIO 경고2개는 기존과 같다. |
| 복구19개 | 서명/범위/hash/중복/누락/미래/자원 모순 거절, 철회/원본 변경/만료·별도 승인, 20동시 승인1효과, 늦은 worker ACK 무효화, 감사 실패 전체 rollback·append-only |
| GPU6개 | Kubernetes API fixture의 CUDA 명령/고정 자원, 정상/실패/취소→원시 GPU1000ms/CPU1,000,000 millicore-ms·Credit1000μC 1회, 생성 응답 유실 후 journal 재시작, 다른 profile/용량 거절 |
| 독립 관측21개 | CPU/GPU 각각 정상·누락Pod·실행중Job·NotReady·범위·만료·실행SA·변조·없는Job, 개인키 CLI0600/덮어쓰기 거절, 양쪽 observer→서명→API 별도승인→원자 반환 |
| 별도 프로세스1개 | CLI/실제 HTTP의 evidence 제출, API 프로세스 재시작, 별도 관리자 승인과 재전송, read-only reconcile |
| 품질 | ruff113파일, mypy86 source(check_untyped_defs), OpenAPI 일치, 요구268행/원본11checksum·문서 링크 |
| 패키지 | 6개 workspace 패키지 wheel을 offline build, frozen offline sync. 별도 venv에 agent/evidence wheel과 고정 crypto 의존성을 설치하고 서명 왕복·서버 패키지 부재를 확인했다. 별도 설치는 registry cache가 부족해 네트워크를 사용했다. evidence/cryptography50.0.1 추가, 전이 의존성의 정확한 버전/hash는 uv.lock 참조 |
| 기존 DB | 실제2 DB 010→011 및 migration 재실행, 각46테이블 모든 행 hash/개수 보존,001~010 checksum 동일, 새4테이블0행, 두 DB 종료 |
| 실제 cluster | 지정 local context read-only nodes/kube-system 조회. AMD64 workstation1·ARM64 spark-6bd6 Ready/GPU각1. 새 작업·RBAC·설치 없음 |

증거: [업그레이드](../evidence/recovery-gpu-upgrade-2026-09-17.json), [readiness](../evidence/gpu-readiness-2026-09-17.json). 과거 Unknown250m/256Mi·조사Open/revision2와 확정 원장4행은 그대로다. 이번 실제 DB에 GPU pool seed/가격/지급/집행/추가 관리자/실제 issuer/복구 승인은 적용하지 않았다.

통합 시험에서 발견한 PostgreSQL timestamp `+00:00`와 agent `Z` 표기의 불일치를 observer 내부 비교에서 동일 시각으로 정규화했다. 서명 challenge 원문은 변경하지 않는다. CLI 재시작과 GPU Credit 정산을 포함한 최종 시험으로 검증했다. 시험 fixture 초기 작성 중 입력 필드/DB 이름/인증 helper가 맞지 않아 실패한 것은 fixture를 수정한 후 재검증했다.

```bash
.venv/bin/ruff check packages scripts tests
.venv/bin/ruff format --check packages scripts tests
.venv/bin/mypy packages/evidence/src packages/server/src packages/agent/src packages/client/src packages/cli/src packages/training-sdk/src
.venv/bin/python scripts/openapi.py --check
.venv/bin/python scripts/check_design.py
.venv/bin/pytest -q
.venv/bin/uv sync --all-packages --frozen --offline --cache-dir .uv-cache
.venv/bin/uv build --all-packages --wheel --offline --cache-dir .uv-cache --out-dir .local/recovery-v014/wheels
```

CUDA 계산을 실제 실행한 것은 아니다. GPU fixture와 독립 관측 fixture는 신뢰 경계/회계/HTTP 연결의 증거이며 real kubelet/device plugin/driver/네트워크 격리의 증거가 아니다. 다음 G-01/R-14 실제 검증 기준을 [인계](status.md)에 기록했다. 일반 원시 구간 정정, 물리 소비 hard ceiling, 멀티노드/ETA/추론/제한 kubeconfig와 운영 gate는 남는다.

## v0.13까지 누적 수행 결과

| 검사 | 결과 / 범위 |
|---|---|
| pytest 전체 | 최종 전체 **169 passed, 2 dependency deprecation warnings, 220.55초**. CR-04a 새 시험13개와 API 재시작을 포함한 독립 API/CLI/worker 여정 확장을 검증했다. 이후 표현 불가능한 기간 종료 입력의422 처리 보완 후 관련13개를 재검증해 모두 통과했다(20.55초). |
| DB | 임시 **실제 PostgreSQL 16.2**; 테스트별 DB 생성·migration·삭제, suite 끝 server 종료 |
| API 동시성 | 같은 key 20개 병렬 제출 → workload/attempt/operation/outbox/audit/idempotency 각각 1개; 다른 payload 409 |
| 인가 | 다른 프로젝트 workload/operation/usage/list 404, 계정 비활성 후 멱등 cache도 401 |
| transaction | migration 재실행·checksum 변조 거절, 중간 실패 rollback, 복합 tenant FK 거절, 공유 guard 병행·철회 배타 lock |
| cancel | If-Match 428/412, 동일 key 재시도 성공, 취소 먼저 적용 후 늦은 Prepare는 Superseded |
| 장애 | 외부 효과 후 crash 주입·lease 재claim·늦은 worker ACK·DeadLetter/reconcile에서 중복 효과 없음 |
| 반환 불확실 | Stopping/Unknown/ReleaseUnknown 유지, cancel operation 미완료·재시도 |
| CLI 실제 연결 | loopback API subprocess + 별도 worker subprocess + CLI subprocess로 제출·상태·취소·usage·exit code·wait timeout 검증 |
| 명령/ACK | 반복 checkpoint와 grant revision별 효과 key, 연속 ACK hole 보존 |
| 입력/계약 | unknown field·과대 body·미지원 capability·bool-as-integer 거절, validate에 workload 쓰기 없음 |
| ruff | 101 Python 파일 포맷 확인, lint 통과 |
| mypy | 선택한 package source 78개 파일 통과; check_untyped_defs 기준, 전체 strict typing 완료를 뜻하지 않음 |
| OpenAPI | 생성 snapshot 일치; 실행 중 DB/credential 없이 생성 가능 |
| 독립 설치 | 별도 venv에서 CLI/client에 server/Kubernetes 없음; SDK에 server/Kubernetes/torch 없음 |
| uv | 47개 package lock 확인, 개발 환경 frozen sync; 기존 Conda 환경 변경 없음 |
| 원격 CI | workflow 정의만 추가, 실제 CI 서비스 실행·배포 없음 |

pytest 경고 2개는 고정한 Starlette TestClient의 httpx/AnyIO deprecated 경로에서 발생했다. 시험 실패는 아니며 이후 의존성 갱신 시 해소 여부를 확인한다. 경고를 숨기지 않았다.

주요 고정 버전: FastAPI 0.141.1, Pydantic 2.13.5, psycopg 3.3.5/pool 3.3.1, Uvicorn 0.53.0, httpx 0.28.1, Typer 0.27.2, pytest 9.1.1, uv 0.12.15. 전체 전이 의존성과 hash는 [uv.lock](../../uv.lock)에 있다. pgserver 0.1.4의 PostgreSQL 16.2는 개발 전용 바이너리이며 테스트 클러스터나 운영 DB 버전과 무관하다.

## v0.4 추가 증거와 한계

| 검증 | 결과와 해당 시험 |
|---|---|
| 계층 quota | 1GPU physical cap에 50개 병렬 승인 → 1개만 승인; 같은 attempt 50개 재승인 → 추가 예약 없음. 사용자 다중 프로젝트 합계와 pool alias의 physical cap 공유 |
| GPU/CPU/RAM·시간 | cap 초과 요청 거절, 할당 전 대기는 시간 제외. 정책 admin/If-Match/멱등성·감사 reason, cap 축소 중 기존 예약 유지, physical 수정 거절 |
| Unknown | runtime 관측 단절과 미확인 Stop에 예약 유지/operation 미완료; 재연결·전체 반환 증거 후 정산·예약 차감 |
| 시간·fencing | timeout 뒤 2초 반환 지연을 overrun으로 기록. 시작 window 지난 Authorize 거절 후 Stop 전까지 예약 유지. Stop 먼저/늦은 Authorize는 할당 생성 없음 |
| crash/재시작 | Authorize 외부 commit 후 crash → lease 회수 → 동일 allocation/deadline, ledger 1행. Preparing에서 철회 시 승인 거절, Running에서 철회 시 cleanup 가능 |
| 회계 | 여러 rank/attempt 구간의 union 100초와 GPU-time sum 150GPU초 산술 시험. UTC 월/연 경계, 중복 종료, 과거 open snapshot 재도착, 관측 high-water, rollback, ledger UPDATE/DELETE 거절 |
| bounded scan | 작은 batch를 연속 조회해 오래 대기한 앞 항목만 반복 선택하지 않음. 프로젝트 가중 fairness나 처리량 SLO 검증은 아님 |
| HTTP/CLI | 별도 API/worker/CLI 프로세스로 quota show → operator set → submit → Running(fake) → cancel → 양의 settled usage·예약 0 |
| upgrade | 001 checksum 유지·002 확장. 데이터가 있는 구버전 fixture의 workload/billing team backfill·기존 token/ledger 보존·새 admission 시험. `.local` 실제 개발 DB(기존 작업 0개)도 001→002 적용 및 init 재실행 확인 |

추가 코드: [scheduler](../../packages/server/src/gpu_platform/application/scheduler.py), [migration 002](../../packages/server/src/gpu_platform/adapters/postgres/migrations/002_quota_accounting.sql), [upgrade 시험](../../tests/test_upgrade.py). 계약은 [quota·시간·회계](quota-accounting-contract.md)에 있다.

이 테스트는 DB와 모의 allocation의 일관성을 입증한다. GPU 계산·멀티노드 성능/학습 성공·독립 offline deadline·실제 OIDC·kubeconfig 발급을 입증하지 않는다. v0.4 신원 철회는 test DB writer로 시험했다. 아래 v0.5에서 공인 관리 API와 admission의 경합으로 검증을 확장했다. 새 attempt/재개는 산술 함수의 입력으로만 시험했다. worker 전체 중단 시 종료가 보장되지 않고, 실제 cleanup 지연은 과금 가능한 할당 시간으로 남는다. startup migration은 API/worker 중지 후 forward-only이며 old/new 동시 실행·운영 restore·프로젝트 fairness/지속 부하 시험은 남았다.

## v0.5 추가 증거와 한계

| 검증 | 결과 |
|---|---|
| 관리 API | tenant admin 전용 principal/membership 변경, 타 tenant 404, 자기 principal 변경 409, stale revision 412, key conflict 409, reason/ETag·멱등 결과 보존 |
| 현재 인가 | 관리자 역할 하향 뒤 cached mutation 재전송도 403. membership role 하향 즉시 project 감사 차단; 비활성 신원 401, 타 project 진단/이벤트 404 |
| 철회·복구 | principal/membership 각각 disable→restore 동안 worker가 미실행이어도 old workload는 Stop/반환, 새 제출은 승인. 대기 작업도 재승인 거절. revocation DELETE 거절 |
| 실제 writer 경합 | admin API writer 먼저→admission 거절, admission 먼저→기존 예약 유지 후 Stop. 두 순서를 PostgreSQL guard와 thread 동기화로 재현 |
| 원자성 | 감사 insert 직후 오류 주입 시 신원 revision·철회 fence·admin idempotency·감사 전체 rollback, 동일 key 정상 재시도 |
| 감사/진단 | signed cursor 변조/교차 actor·project·target·endpoint 거절, 역할 변경 후 페이지 거절. workload 사건과 QuotaUnavailable/ReleaseUnknown 사실, raw credential/hash/payload 비노출 |
| CLI E2E | 별도 API/worker/CLI 프로세스로 principal list/show/set·membership list/set·audit list·events/diagnostics 및 이전 submit/cancel/usage 여정 |
| migration | 001/002 checksum 유지. 003의 workload 권한 snapshot·tenant 감사·관리 command·revocation fence. populated legacy fixture의 정상/disabled principal/inactive membership 3개 경우와 복구 후 old workload 차단. 실제 `.local` 빈 개발 DB도 002→003 및 재실행 후 종료 |

구현: [관리 use case](../../packages/server/src/gpu_platform/application/administration.py), [신원 repository](../../packages/server/src/gpu_platform/adapters/postgres/identity.py), [관리 DTO/route](../../packages/server/src/gpu_platform/transport/administration.py), [migration 003](../../packages/server/src/gpu_platform/adapters/postgres/migrations/003_identity_diagnostics.sql), [관리 시험](../../tests/test_administration.py). 계약은 [v0.5](identity-diagnostics-contract.md)에 있다. T-03/04/06 및 FR-02/AT-01·AT-13·AT-17의 부분 증거로 연결하며 기존 267행의 수용 조건은 낮추지 않는다.

운영 인증은 [verifier port](../../packages/server/src/gpu_platform/modules/identity/authentication.py)만 있다. 실제 IdP/JWT 검증·로그인/token exchange를 구현하거나 시험한 것이 아니다. 새로운 신원/credential 생성, 커스텀 역할/팀 위임, 전체 runtime 이벤트 stream, 안정적인 audit snapshot export, 외부 저장/retention은 남아 있다. worker liveness와 ETA는 unknown이다. 관리 쓰기는 tenant guard로 직렬화하므로 대규모 관리 트래픽 처리량/SLO를 보장하지 않는다. 실행 중인 외부 명령의 독립 즉시 철회는 실제 agent 통합 gate다.

## v0.6 추가 증거와 한계

| 검증 | 결과 |
|---|---|
| agent 신원/등록 | tenant admin 전용, project binding 고정, user token/다른 agent credential 거절, 동일 key replay·충돌, 비활성 agent의 신규 제출/통신 거절 |
| 명령/관측 | observation 전 prepare operation Accepted 유지; 연속 ACK hole 너머 결과 미적용, seq/hash/source 충돌 거절, 미관측 7회 polling에도 retry budget 0 |
| 내구 재전송 | 중앙 저장 후 응답 유실·agent 재시작·동일 observation replay, ACK 후 spool만 제거, Stop tombstone/seq/deadline 보존 |
| 실행 fencing | Stop 먼저/늦은 Authorize·Prepare에 재할당 없음; 중복 Authorize에도 같은 rank allocation/deadline, 2초 overrun 관측 |
| 관측 단절 | 비활성·stale snapshot에서 Unknown/예약 유지. fresh snapshot 회복 시 Bound와 Held/Healthy 복구; release_state가 Unknown에 남던 기존 오류 수정 |
| journal 실패 | single-writer file lock, journal 분실 시 실행 거절, 논리 spool 상한 초과 rollback, 잘못된 source/ACK 범위 거절, 원격/잘못된 HTTP origin 차단 |
| DB 소유권 | attempt/project/agent와 observation/command/agent 복합 FK, 명령 변경·관측 삭제 거절; 등록 이전 attempt는 내장 runtime 유지 |
| 실제 HTTP/프로세스 | API·worker·CLI·agent 별도 subprocess, 매 처리마다 agent 재시작; CLI 등록/조회 → submit → Running(fake) → cancel → ReleaseVerified/양의 사용량/예약 0 |
| migration | 001~003 checksum 그대로, 004 추가. populated legacy 3개 fixture와 기존 57개 회귀 포함. `.local` 003→004·init 2회, 기존 workload/ledger/audit 각 0행과 token 보존 후 DB 중지 |
| cluster 조사 | 명시적 첨부/local context에서 nodes·kube-system UID·endpoint/CA hash·StorageClass·인가만 조회. [CPU 통합 준비](cpu-integration-preparation.md)에 사실/제안/미확인 분리 |

새 [agent 시험](../../tests/test_agent_transport.py) 10개와 기존 [프로세스 시험](../../tests/test_cli_http.py)의 독립 agent variant 1개를 추가했다. [migration 004](../../packages/server/src/gpu_platform/adapters/postgres/migrations/004_agent_transport.sql), [agent journal](../../packages/agent/src/gpu_platform_agent/journal.py), [runtime routing](../../packages/server/src/gpu_platform/adapters/agent_runtime.py), [전송 계약](agent-transport-contract.md)이 구현 경계다. 추가 third-party 의존성 없이 기존 uv.lock을 보존했다.

이 journal은 SQLite 안에서 **모의 실행 상태와 관측만** 원자화한다. 실제 Kubernetes create와 SQLite의 원자성, node partition 시 물리 반환, 독립 deadline, CSI fsync/재배치·HA를 검증한 것이 아니다. spool 상한은 미ACK payload의 논리 byte 수이며 전체 디스크/command history의 hard cap이 아니다. 중앙 명령/관측은 append-only이며 retention/큰 backlog 처리량·fairness/운영 SLO는 미검증이다. refresh/poll은 batch 제한이 있지만 30초 freshness 내에 대규모 실행을 모두 처리한다는 보장은 없다. 신원 회전·source 교체·DB restore/dispatch epoch·완전한 Execution CRD/admission은 후속이다.

## v0.13 CR-04a 추가 증거

[정정/기간 시험13개](../../tests/test_credit_corrections.py)를 추가하고 [독립 API/CLI 시험](../../tests/test_credit_cli.py)에 요청 후 API 재시작→다른 관리자 승인→재전송·기간 조회를 연결했다. 새13개는19.95초, 기존 Credit 관련37개는42.20초에 통과했다. 초기 시험 fixture의 잘못된 HTTP 메서드·오류 응답 경로·UTC 입력을 수정한 후 검증했다. 최종 전체 결과는 위 표다.

| 검증 | 결과 |
|---|---|
| 승인 원자성 | 같은 요청20동시 승인→결정/posting 각1개; 현재 권한을 확인하고 같은 key 재전송 결과 보존 |
| 환급/원본 | 두 전체 환급 요청 경합→1성공/1 source 변경 거절. 원본 순비용 초과/0·부적합 금액 거절 |
| 권한 | 자기 승인 거절, requester 비활성 시 승인 거절, approver 하향 뒤 cached replay403. 타 project404·관리자/manager read 범위·cursor 교차 scope 거절 |
| 실패 복구 | request/decision 감사 insert 후 오류→요청/결정/posting/admin_commands/audit rollback. 정정 posting DB 오류→503/Pending 유지, 정상 재시도1효과 |
| 금액·물리 분리 | 승인된1μC 상쇄가 wallet 및 네 scope 비용에 반영. 원시 ledger/priced_usage/rounding group/hold/reservation 원본은 동일 |
| 기간 채무 | 합성된 과거 월3000000μC 비용은 현재 월 추가 지급으로 해결되지 않음. 별도 승인 상쇄 뒤 과거 gate 해소/현재 지급액만 available 유지 |
| 만료/정밀도 | FIFO 지급 projection·38자리 추가 비용을 정확한 정수로 처리. 과거 지급700000 중 Unknown hold630000 보존·미사용70000 만료·spendable0 |
| 불변식 | 요청/결정 DELETE 및 Rejected 결정의 posting INSERT 거절. 미반환 reservation이 생기면 요청/승인 모두 거절 |
| 대기 진단 | 부족 principal scope/needed/available은 admin만 조회, 일반 응답은null; 승인 뒤 상세 초기화 |

두 실제 로컬 DB를 **009→010 upgrade하고 migration을 재실행**했다. 기존 control/fake_runtime44개 테이블의 행 수·내용 hash와001~009 checksum을 보존했다. attempts.credit_wait_detail 및 credit_postings.correction_id의 새 NULL 필드만 이전 내용 hash 비교에서 제외했다. 신규 정정2개 테이블은 비어 있고 두 DB는 종료했다. 실제 가격/지급/집행/권한/정정은 바꾸지 않았다. [보존 증거](../evidence/credit-corrections-upgrade-2026-09-17.json)를 확인한다.

[010 migration](../../packages/server/src/gpu_platform/adapters/postgres/migrations/010_credit_corrections.sql)과 순비용 view를 추가했고, 원래 가격 exact fraction/Charge·물리 원장·과거 증거는 수정하지 않았다. source API/CLI·OpenAPI를 갱신했고 의존성은 추가하지 않았다. 두 관리자 fixture는 임시 DB에만 생성한다. actual credential/가격/grant/집행/정정은 바꾸지 않는다.

이 시험은 확정 비용의 금액 정정과 projection을 검증한다. 실제 Unknown의 종료 시각 복원/반환 attestation·운영 finance role/OIDC·물리 소비 hard ceiling·운영 복원/부하는 아직 없다. 따라서 CR-04a 완료이며 CR-04b와 CR-05가 남는다. 금액 정정 capability만 켜고 원시 자원시간 정정 capability는false다.

## v0.12 CR-03 추가 증거

[Credit 실행 시험14개](../../tests/test_credit_execution.py)와 [독립 HTTP/CLI/worker](../../tests/test_credit_cli.py)를 검증했다. 전체 최종 실행 명령은 `.venv/bin/pytest -q`이며156개가187.65초에 통과했다. 앞선 CR-03/02/upgrade/quota 관련55개도70.92초, 확장한 프로세스 시험1개도8.77초에 통과했다. 최종 전체 결과에는 이후 추가한 과거 월 채무 gate 시험까지 포함된다.

| 검증 | 결과 |
|---|---|
| 원자 승인 | 공유 지갑630000μC에50동시 승인→hold/quota/grant/snapshot/Authorize 각1개. 동일 attempt20회 반복도 추가 효과 없음. 하나의 wallet 예약과 네 budget 연결 |
| 일부 실패 | 가격/예산 미설정·budget/quota 부족·감사 오류에서 snapshot/period/hold/quota/outbox 전체 rollback. 별도 wait_reason 기록 |
| 합계/정책 변경 | 개인 budget을 다중 project/alias에서 합산. cap 축소/team 변경 후에도 기존 가격·소속·hold 보존 |
| 실행/취소 | Running→cancel→확정 Charge1회·미사용 hold 반환. 할당 전 취소의0사용량 반환과 늦은 Authorize 차단 |
| 장애/복구 | Unknown 관측/기한 경과는 예약·tenant gate 유지. 유효 Stop 뒤 반환. Charge INSERT 실패 시 원시 ledger/quota/hold rollback·lease 회수 재시도로1회 정산 |
| 기간 | 실행/정리 상한이 UTC 월을 넘으면 원자 거절. 합성된 과거 월 terminal evidence의 Charge가 지급액을 넘으면 hold 반환 뒤에도 신규 승인/available 보류 |
| 전환/권한 | legacy pending 시409, 정리 후 enable, 옛 workload=false/새=true. 관리자 하향 뒤 cached replay403. 가격 미설정은 보류 |
| 독립 프로세스 | 가격/지급/네 budget→활성화→CLI submit→별도 worker 모의 실행→CLI cancel→별도 worker Charge/예약 반환 |

두 기존 로컬 DB의008→009 migration을 두 번 적용했다. 기존41개 테이블의 행 수·내용 hash와001~008 checksum이 동일하며 workload의 additive credit_enforced=false 필드만 비교에서 제외했다. 새 enforcement/hold/hold_budget3개 테이블은 비어 있다. 실제 Unknown250m/256Mi·조사Open/revision2·확정 원장과 과거 증거를 보존했다. [보존 결과](../evidence/credit-execution-upgrade-2026-09-17.json)를 기록하고 두 DB를 종료했다. 실제 가격/지급/집행 설정이나 cluster 호출은 하지 않았다.

[009](../../packages/server/src/gpu_platform/adapters/postgres/migrations/009_credit_execution.sql), [CreditExecution](../../packages/server/src/gpu_platform/adapters/postgres/credit_execution.py), [scheduler](../../packages/server/src/gpu_platform/application/scheduler.py), [worker](../../packages/server/src/gpu_platform/application/worker.py), [OpenAPI](../../api/openapi.json)가 현재 구현이다. ruff96파일·mypy74 source·OpenAPI 일치·문서 검사를 통과했고 의존성 변경은 없다.

현재 금융 쓰기는 tenant 단위 직렬화다. 처리량/HA·grant별 만료 배분·승인된 과거 채무 해결/금액 정정·물리 hard ceiling은 입증하지 않았다. 기존 실제 CPU 통합에 Credit을 켠 새 시험도 아니다. capability는 tenant의 신규 승인 예산 집행만 표시하며 `physical_spending_ceiling=false`다.

## v0.11 CR-02 추가 증거

[관리 API/DB22개](../../tests/test_credit_management.py), [실제 HTTP/CLI1개](../../tests/test_credit_cli.py), [007의 Charge 원장 upgrade1개](../../tests/test_credit_upgrade.py)를 추가했다. 전체141개 통과 후 최종 upgrade1개를 별도로 검증해 총142개다. 같은key20동시 지급→Grant/posting1개, 다른key/같은revision20개→1성공/19 stale, 관리자 role 철회 후 cached replay403, 다른 scope404, signed cursor/현재 membership 검사를 확인했다. 가격 게시/bind·지급·budget 각각 감사 실패 후 데이터/멱등 기록 전체 rollback을 검증했다.

정규 정수 문자열,38자리 잔액 차이, 타 사용자 Charge/Grant 비노출, read snapshot 도중 다른 정산 commit에도 같은 결과, 이전 가격 snapshot 불변, UTC 월/윤년/virtual bucket·만료 grant 제외, grant 기간 trigger/tenant FK/append-only를 검증했다. 별도 API와 CLI 프로세스에서 publish→bind→grant→budget set/show→rates/balance/quote/entries를 수행했고 workload/reservation은 생성되지 않았다.

실제 두 개발 DB007→008/재실행에서 기존36개 control/fake_runtime 테이블의 행 수/내용 hash와001~007 checksum을 보존했다. 새 관리5개 테이블은 비어 있다. [보존 증거](../evidence/credit-management-upgrade-2026-09-17.json)에 Unknown250m/256Mi·조사Open/revision2 유지와 DB 종료를 기록했다. 실제 단가/예산을 배정하지 않았다. 별도 임시007 DB의 기존 Charge가008 이후 동일하게 재조회/재처리되고 신규 Grant와 공존하는 것도 검증했다.

공개 API 계약은 [OpenAPI](../../api/openapi.json)에 갱신했다. 운영 OIDC/세분화 위임·가격 Draft/retire·grant 회수·원자 hold/예산 집행은 아직 미구현이다. credit_management=true, credit_budget/period_budget=false를 유지한다. 전체 가중 완료율/coverage 비율은 측정하지 않았다.

## v0.10 CR-01 추가 증거

[계산9개](../../tests/test_credit_math.py)와 [PostgreSQL9개](../../tests/test_credits.py)를 추가해118개 전체 회귀가 통과했다. 순수 정수/Fraction의 차등 가격·큰 정수·0단가·입력 거절·분할/순서 불변·UTC offset/윤년/연말을 확인했다. 실제 DB에서12 source×4회/8동시 worker→posting12개/총4μC,20동시 publish→version1개, 재연결·다중 attempt 누적/μC0 posting, 소속 snapshot, 월별 기간, Unknown 보존, 미래/누락 가격·open interval·legacy 소급 거절을 검증했다. DB의 게시 가격/원장 불변·정수/tenant FK/월 제약, posting 실패 시 period/usage/projection 전체 rollback, projection 불일치 거절을 확인했다.

기존 두 개발 DB를006→007 upgrade하고 migration을 다시 실행했다. 기존 control/fake_runtime 모든 테이블의 행 수/내용 hash와001~006 checksum을 보존했다. [증거](../evidence/credit-foundation-upgrade-2026-09-17.json)의 새 Credit8개 테이블은 비어 있다. 실제 실패의 Unknown250m/256Mi 및 조사Open/revision2·기존 원장/credential은 유지한다. 두 DB는 종료했고 실제 API/worker/agent를 실행하지 않았다.

Credit port는 아직 공개 API나 실행 승인/정산 경로에 연결되지 않았다. 사용자 지급/차감 집행·예산 관리·원자 hold·금액 정정과 운영 대조/repair는 CR-02~05다. 가격 snapshot은 workload의 meter별 단일 class이며 mixed GPU profile은 확장 전 지원하지 않는다. 현재 credit_budget/period_budget=false를 유지한다. OpenAPI/uv.lock과 패키지 의존성은 그대로다.

## v0.9 관측 오류·조사 증거

[조사 시험](../../tests/test_investigations.py)10개를 추가했다. 잘못된 시각/수량/중복 allocation/예약 범위 초과에 attempt만 Unknown·원장 rollback, 다른 project 처리, 같은 오류 이력 폭증 방지, valid Stop 후 한 번 정산/Recovered, stale lease 쓰기 차단, snapshot decode 오류, 권한·ETag/멱등성·감사 실패 rollback·append-only/FK를 검증했다. 별도 API/CLI 프로세스에서 조사 list/show/open/review/events도 확인했다. 기존 [CPU 시험](../../tests/test_cpu_jobs.py)의 diagnostics mode 검증2개도 추가 확인했다. 마지막 진단 원인 초기화 수정 후 investigation/worker recovery/CPU 관련36개를 다시 실행해 모두 통과했다(26.82초).

원래 개발 DB와 `.local/cpu-live` DB에서006 migration을 두 번 실행했다. 기존 workload/attempt/reservation/usage interval/ledger/principal/agent/audit의 row count+content digest,001~005 checksum을 대조해 모두 보존했다. 실제 실패의 조사 사건 `8fe0e082-b569-405f-ab75-210c03e258e9`를 backfill하고 API/CLI로 EvidenceUnavailable 검토를 기록했다. revision2/Open·Unknown250m/256Mi를 유지하고, 리뷰 전후 원장/할당/credential에 변화가 없음을 확인했다. 리뷰 감사1행만 추가됐다. [결과 JSON](../evidence/investigations-upgrade-2026-09-17.json)은 credential을 포함하지 않는다.

Credit은 설계만 추가했다. 원본267행에 UR-02를 추가해268행/원본11 checksum을 검증한다. 사용자 별도 결제는 범위 밖이며 실제 자원별 단가/기간 배정량은 미정이다. 새로운 패키지 의존성은 없다. 두 DB와 임시 API는 모두 중지했다.

## v0.8 실제 CPU 통합

[검증 보고서](cpu-cluster-validation.md)와 [증거 JSON](../evidence/cpu-cluster-2026-09-17.json)에 실제 UID·시간·image·권한·정리·보류 예약을 기록했다. 원격 I/O 완료 후 관측 시각 기록, Pod terminal-evidence finalizer와 조건부 cleanup을 수정했다. 회귀는 원격 I/O 중 스케줄/종료, terminal 보존·finalizer 제거 중 오류/재시작, finalizer 유실 거절, parent 선삭제 후 정리 4개를 추가했다. 과거 증거는 아래 버전별 이력으로 보존한다.

## v0.7 추가 증거와 한계

| 검증 | 결과 |
|---|---|
| CPU profile/회계 | GPU0인데 CPU/RAM 예약·정산 유지, 전용 500m physical cap에 250m 요청 3개 중 2개만 승인, 잘못된 pool/수량/runtime 교차 입력 거절 |
| 자연 완료 | API → outbox → CpuJournal → 장애 주입 Kubernetes API → Succeeded/Failed → ledger 1회·예약0. GPU-ms 0, 1초 CPU 250000 millicore-ms |
| 취소 | UID/resourceVersion test를 포함한 deadline patch 후 실제 terminal fixture 전에는 취소 Accepted·예약 유지, 모든 종료 시 Cancelled/ReleaseVerified |
| create 불확실성 | POST 효과 후 응답 유실·재시작에 GET 회복·추가 POST 없음. POST 시도 후 404에도 재생성/미할당 반환 금지. list 실패 전에 Job UID 내구 저장 |
| 증거 검증 | 노드 비정상/Job UID 교체/spec 변경/Pod hostNetwork/관리자 credential 거절. 알려진 Pod 누락 시 반환 미확정. 늦게 관측한 기한 전 완료는 Succeeded 유지 |
| TLS HTTP | 임시 인증서의 실제 HTTPS fixture에 GET/POST/JSON PATCH/UID DELETE 왕복, 명시 CA hash/owner-only token, 환경 proxy 무시·redirect 거절. 실제 cluster 인증 시험은 아님 |
| upgrade 호환 | 기존 001~004 checksum 보존·005, populated legacy 3개 fixture. v0.6 outcome 없는 관측의 원래 hash 유지·동일 seq replay. 기존 journal/runtime 자동 전환 없음 |
| 환경/배치 | 지정 cluster 2026-09-17T02:04:04Z 읽기 전용 재확인. 검토용 namespace/SA/RBAC/quota/network manifest와 명시 설정·작업 예제 작성; 미설치 |

[CPU adapter 시험](../../tests/test_cpu_jobs.py) 16개, [HTTPS 시험](../../tests/test_kubernetes_https.py) 1개와 기존 [agent 시험](../../tests/test_agent_transport.py)의 v0.6 replay 1개를 추가했다. 이전 68개와 합계 86개가 통과했다. [CPU 계약](cpu-job-contract.md), [CpuJobs](../../packages/agent/src/gpu_platform_agent/cpu_jobs.py), [CpuJournal](../../packages/agent/src/gpu_platform_agent/cpu_journal.py), [Kubernetes HTTPS](../../packages/agent/src/gpu_platform_agent/kubernetes_http.py), [migration 005](../../packages/server/src/gpu_platform/adapters/postgres/migrations/005_cpu_jobs.sql)를 연결한다.

v0.7 종료 당시에는 실제 CPU Job 실행, image pull, 제한 SA의 Rancher 인증, namespace/RBAC admission, NetworkPolicy 강제, controller/GC·node partition의 실제 반환 증거가 없었다. v0.8에서 확보한 부분 증거는 위 최신 보고서를 따른다. adapter는 watch 대신 bounded relist이며, 모호한 create/종료 증거가 없는 작업의 자동 조사·해제는 미지원이다. CPU API fixture 결과를 GPU/멀티노드·독립 deadline·운영 지원 증거로 바꾸지 않는다. 추가 runtime 의존성은 없으며 uv.lock과 기존 환경을 보존했다. `.local` DB도 004→005/init 2회 후 중지했으며 기존 workload/ledger/audit/agent 각 0행과 credential/checksum을 보존했다.

## 실제 파일 연결

| 티켓·요구 연결 | 구현 / 실행한 시험 | 아직 남은 범위 |
|---|---|---|
| T-01 / 모듈·headless 기반 | [workspace](../../pyproject.toml), [import/명령 검사](../../tests/test_boundaries_protocol.py), [CI 정의](../../.github/workflows/checks.yml) | remote CI 실행, 실제 agent arm64 image |
| T-02 / NFR-01·AT-17 일부 | [migration/UoW](../../packages/server/src/gpu_platform/adapters/postgres/database.py), [DB/API 시험](../../tests/test_api_transactions.py) | 운영 upgrade 공존/복원, 실제 agent 다중 attempt 연계 |
| T-03 / FR-02·AT-01 일부 | [identity repository](../../packages/server/src/gpu_platform/adapters/postgres/identity.py), 동일 DB/API 시험 | 운영 OIDC verifier·신원 발급/만료·팀 위임·공유 cluster 신원 |
| T-04 / FR-34·AT-17 일부 | [API](../../packages/server/src/gpu_platform/transport/api.py), [생성 계약](../../api/openapi.json), 동일 DB/API 시험 | 전체 관리 API·events/attempts·완성 WorkloadView·release 호환 fixture |
| T-05 / AT-17 일부 | [worker](../../packages/server/src/gpu_platform/application/worker.py), [복구 시험](../../tests/test_worker_recovery.py) | 실제 Kubernetes agent 명령/관측·운영 dead-letter 진단/인가된 재처리·지속 부하 시험 |
| T-06 / FR-34·AT-13 일부 | [CLI](../../packages/cli/src/gpu_platform_cli/main.py), [HTTP/프로세스 E2E](../../tests/test_cli_http.py) | 실제 runtime·자연 완료/재개·전체 대표 사용자 여정 |
| T-07 / SA-01·03·04 일부 | [agent 명령 타입](../../packages/agent/src/gpu_platform_agent/commands.py), [로컬 전송/내구 시험](../../tests/test_agent_transport.py), HTTP E2E | 실제 Execution/Job·공유 cluster 신원/admission·Checkpoint와 PVC journal 내구성/HA |
| T-09 / FR-07·시간·회계 일부 | [정책/예약](../../packages/server/src/gpu_platform/adapters/postgres/policy.py), [회계](../../packages/server/src/gpu_platform/adapters/postgres/accounting.py), [quota·복구 시험](../../tests/test_quota_accounting.py), [구간 산술](../../tests/test_accounting_math.py) | 실제 GPU 증거·독립 deadline·재개·기간 정정/운영 gate 미구현; CR-03 신규 승인 예산 집행은 연결 |
| T-08 / CPU 일부 | [CPU adapter/회계 fixture](../../tests/test_cpu_jobs.py), [TLS fixture](../../tests/test_kubernetes_https.py) | 실제 CPU 정상 완료·취소·create 복구·SA 인증·GC 부분 검증; NetworkPolicy/노드 단절/독립 deadline/미확정 정정 미완료 |
| T-07~11, R-01~07, UR-01 | 설계와 후속 gate 유지 | 실제 K8s/GPU·ETA/checkpoint·추론·kubeconfig 발급·운영 복원·UI 미구현 |

기존 traceability 267행의 수용 조건은 그대로다. 위 부분 시험만으로 FR/AT 전체 행을 완료 처리하지 않는다. `tests/acceptance/...`는 여전히 미래 경로이며 현재 시험 경로는 위 표가 작성 원본이다.

## SA 처리 상태

- SA-01: 본 명령 계약 수정, action별 key 타입/시험 적용. fake Authorize 적용. 실제 Checkpoint/Authorize 실행은 후속.
- SA-02: READ COMMITTED와 guard mode·retry 계약 반영, 공유 guard/철회 경합 시험. 계층 quota bucket 정렬 잠금 및 50개 승인 경합 시험 적용.
- SA-03: package/port/UoW/import 경계 적용·독립 설치 확인. 모든 후속 모듈과 full strict typing 검증 완료는 아님.
- SA-04: single writer/PVC journal·ACK 규칙 확정, ACK 순서 타입 시험. 로컬 SQLite 저장·ACK replay·single writer·분실/spool 초과 시험 적용. 실제 CSI/PVC 재배치/HA 미검증.
- SA-05: bounded DB pool/claim·aging/retry/body/page 제한 적용. agent 논리 spool 상한/rollback과 poll/refresh batch 제한 적용. 프로젝트별 fairness·디스크 총량/stream 용량·운영 retention/부하 시험은 후속.
- SA-06: protocol 1.0/0.1 개발 릴리스·OpenAPI·checksum migration 적용. 직전 minor가 없으며 혼재 버전·장기 backlog 시험은 후속.
- SA-07: gateway 책임/구현 순서 확정, capability=false. 보안/프로토콜 구현·시험 미착수.
- SA-08: 개발 profile 제안 확정. 20 concurrent submit과 50 concurrent admission 외 1,000 pending/replica 비교·운영 SLO 측정은 미수행.
- SA-09: 독립 deadline·실제 반환 공급자 미정, 실제 GPU 통합/운영 gate 유지.

## 재현과 종료 상태

[제품 README](../../README.md)의 frozen sync·검사·로컬 실행 명령으로 재현한다. 테스트가 생성한 임시 DB/HTTP 프로세스는 종료·삭제했다. 개발용 `.local` 데이터는 Git에서 제외하고 보존하며 이번 세션 종료 전에 로컬 개발 PostgreSQL도 중지한다. API/worker 상주 프로세스는 남기지 않는다. 다음 세션은 `scripts/local_postgres.py`와 server init/api/worker로 다시 시작한다.
