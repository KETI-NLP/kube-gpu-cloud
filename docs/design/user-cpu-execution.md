# UW-02b/03b2 — 일반 사용자 CPU 실행

v0.74 추가: [저장소·Secret 계약](user-cpu-references.md)이 이 문서의 v0.73 참조 금지를 대체한다. 운영자 승인 매핑과 두 단계 신원 검사를 갖춘 단일 CPU 참조 실행을 구현했다. 아래 실제 수용 결과는 참조 없는 v0.73 실행의 이력이며 새 storage/Secret의 실제 수용을 뜻하지 않는다. ARCH-01 도메인 의존성 문제도 v0.74에서 해결했다.

v0.73은 불변 WorkloadSpec → 현재 권한/정책 → quota·내부 Credit 예약 → 전용 에이전트 → Kubernetes Job → 관측/취소/기한/정산을 연결한다. 사용자 명령을 고정 smoke 코드로 대체하지 않는다. 실제 수용 여부와 시험 수는 [현재 상태](status.md), [검증 기록](../evidence/user-cpu-execution-2026-09-20.json)을 따른다.

## 범위와 API

최초 실행 capability는 `container-v1`, 단일 node, GPU0, 최대60초, CPU≤32000m, RAM≤128GiB다. storage/Secret 참조·SDK 보고·checkpoint·torchrun/LWS는 실행 요청에서422로 거절한다. 이 제한은 전체 제품 요구사항을 축소하는 정책이 아니라 이번 실행 adapter의 수용 범위다. 실제 admission은 기존 프로젝트/물리/사용자 quota와 예산 중 더 작은 한도를 적용한다.

- `POST /api/v1/user-workloads/{id}:start`: Bearer, `If-Match`, `Idempotency-Key`. AwaitingAdmission 또는 유효하고 미전송인 Reserved 의도를 시작한다. 응답200은 실행 요청/예약 영수증이며 Pod 실행 성공이 아니다.
- Python `Client.start_user_workload(id, revision, key)`와 `gpuctl user-workload start ID --revision N --key KEY`가 동일 API를 사용한다. 제출/상태/취소 명령은 기존 경로를 유지한다.
- GET 응답의 `execution`은 workload/attempt/agent 식별자와 phase/outcome/health/release_state/desired/stop_reason을 제공한다. `reservation_active`는 실행 반환 증거를 기준으로 계산한다. idempotent 응답은 과거 영수증이므로 최신 상태는 GET한다.
- `state=ExecutionRequested`는 의도 연결 상태다. 실행 결과는 `execution.phase/outcome`에서 읽는다. 취소는 revision을 올리고 Stop을 발급하며 즉시 반환 완료로 표시하지 않는다.
- 기존 `/api/v1/workloads/{execution.workload_id}/diagnostics`로 시간 사용량, quota/Credit hold, 명령 상태와 unknown ETA를 조회한다. raw argv/env를 진단 응답에 넣지 않는다.
- 기록된 attempt/Pod UID의 로그는 기존 명시적 log-reader lease와 독립 log provider 경로를 사용한다. 이 runtime의 고정 container 이름은 `workload`다. 승인/현재 권한/UID/컨테이너 신원·전송 크기/시간 제한은 유지하며 사용자가 임의 경로/container를 지정할 수 없다. 실행 등록만으로 로그 provider가 활성화되지는 않는다.

## 데이터와 트랜잭션

migration044가 `user-cpu` coordinator와 `kubernetes-user-cpu-experimental` 실행 유형, 불변 `control.user_workload_executions` 연결을 추가한다. submission·project·pool·owner·revision/policy digest·accounting workload·attempt·전용 agent를 FK와 trigger로 대조한다. 기존043까지와 원장은 수정하지 않는다.

시작은 현재 owner 권한·철회 이력·서버 정책·Credit 집행·전용 agent를 검사하고, 기존 계층 quota와4범위 예산을 공용 예약 함수로 한 트랜잭션 안에서 확보한다. Reserved에서 시작할 때 이전 subject를 실행 유형으로 변경하지 않는다. 미전송 증거와 유효 시작 창을 확인한 후 이전 hold 반환과 새 실행 hold/연결/Authorize/outbox/audit/idempotency를 같은 커밋으로 처리한다. 새 예약 실패 시 전체 롤백되어 이전 예약이 유지된다.

전용 agent가 없으면409이며 fake runtime으로 대체하지 않는다. 일반 legacy API의 `require_batch`는 유지하고 worker/scheduler의 명시적 dispatch 경계만 새 coordinator를 허용한다. 권한/정책 재검사는 시작과 dispatch 직전, scheduler 관측에서 수행한다. 정책 revision 교체는 보수적으로 기존 실행을 PermissionRevoked 사유로 중지한다. 이미 발급된 짧은 grant와 분산 네트워크 사이의 즉시 철회/독립 fence는 보장하지 않는다.

## 실행 바인딩과 보안

에이전트 운영자 설정이 TLS endpoint/CA·token 경로, cluster/namespace/scope/node/SA UID, project/pool, architecture, DNS와 network profile을 고정한다. 사용자는 이 설정을 제출할 수 없다. journal은 설정 digest 변경을 거절한다. workload SA의 token mount 금지, namespace scope·node 압력/Ready/taint·SA UID/설정을 인증된 API GET으로 대조한다. SelfSubjectReview에서 agent-execution 이름과 UID를 모두 확인한다.

오프라인 compiler가 만든 suspended Job/NetworkPolicy에 CPU 전용 GPU 비활성 환경(`NVIDIA_VISIBLE_DEVICES=void`)과 운영자가 정한 이미지 pull 정책을 적용하고 실행 manifest 해시를 다시 고정한다. `compiled_sha256`는 원래 compiler 결과의 provenance다. `image_pull_policy=Never`로 캐시 이미지 전용 수용 시험이 가능하다.

Job은 non-root·read-only root·권한 상승 차단·ALL capabilities 제거·workload SA token 비마운트·메모리 scratch `/tmp`·명시 node binding을 사용한다. 사용자 env/argv의 `$`를 Kubernetes 확장으로 변조하지 않는다. 추가 envFrom/Secret mount·host volume·init/ephemeral container·container root/capability/probe/lifecycle 변경은 거절한다. Kubernetes의 동등한 자원 수량 표기와 생략된 false 기본값은 허용한다.

NetworkPolicy는 해당 attempt peer와 고정 DNS만 허용한다. 전용 namespace의 미기록 Job/Pod/NetworkPolicy, UID 교체, 알려진 객체 소실은 inventory에서 격리한다. 이는 CNI의 실제 패킷 차단 수용을 대체하지 않는다. 에이전트 계정은 운영 신뢰 경계이며 사용자에게 그 token을 발급하지 않는다.

## 복구·기한·회계

1. 명령과 생성 의도를 SQLite에 먼저 저장한다. 사용자 CPU runtime만 Prepare 없는 최초 Authorize를 허용하고 기존 시험 runtime은 이전 계약을 유지한다.
2. NetworkPolicy 생성 의도/UID → suspended Job 생성 의도/UID → live 의존성/명세 재검사 → 활성화 의도 기록 → UID/resourceVersion/suspend 조건부 patch 순서다.
3. 활성화 직전에 원래 절대 deadline의 남은 초를 내림 계산한다. 재시작·재전송으로 start window/절대 deadline을 갱신하지 않는다.
4. POST 응답 유실은 GET 대조만 수행하고 같은 attempt로 새 POST하지 않는다. 활성화 patch 유실 후 active Job을 관측하면 같은 UID로 복구한다. 첫 활성화 관측이 start window를 넘으면 중지하며 terminal 전 환급하지 않는다. 인증된 API의409/422 명시 거절은 활성화되지 않았다는 응답을 journal에 기록하고 최신 resourceVersion으로 재시도한다. transport/5xx 불명확 응답과 구분한다. 여전히 suspended라도 지연 patch가 실행될 수 있으므로 성공/환급으로 추정하지 않는다.
5. 활성화 시도 전의 suspended Job·Pod 부재가 확인되면 미실행 반환이 가능하다. 활성화 시도 후에는 전체 알려진 Pod terminal·Job terminal·닫힌 allocation 증거가 필요하다. 404, transport 오류, UID 충돌만으로 quota/Credit을 반환하지 않는다.
6. 기존 worker/accounting이 allocation interval/원장 idempotency와 CPU/RAM 사용량 정산, Credit 사용/미사용 hold 해제, Stop/deadline을 처리한다. GPU 사용량은0이다.
7. 반환 검증 후 기록된 Job/Pod UID에 한해 finalizer/Job을 정리한다. Job/Pod 제거를 다시 확인한 뒤 NetworkPolicy UID 조건부 삭제를 수행한다. journal/중앙 DB 소실·독립 물리 fencing은 별도 운영 복구 과제다.

## 실제 수용 범위와 다음 티켓

[실클러스터 시험 script](../../scripts/validate_user_cpu_live.py)는 `--execute`를 명시해야 변경한다. 새 namespace/RBAC/quota9개, 순차 CPU Job4개와 attempt NetworkPolicy4개를 만들고 정리한다. node는 현재 workstation1 UID, GPU0, Job별250m/256Mi, ≤60초, cached image Never, namespace quota500m/512Mi/Pod2/Job2다. 실제 프로그램2개(sum/JSON)와 취소/기한을 API·CLI·worker·별도 agent process로 확인한다. 새 로컬 DB만 사용한다. script 성공도 SSD SMART/커널 오류 해소나 전체 CNI·다중 사용자 운영 수용을 뜻하지 않는다.

- UW-04a: 위 CPU 실제 수용, Pod UID/log·Credit 사용/반환·정리·프로세스 정지 증거를 남긴다. 실패하면 실제 원인과 유지된 Unknown/hold를 보존하고 일반 실행 수용으로 승격하지 않는다.
- UW-02b/03b3: 운영 승인 storage/PVC/Secret 참조와 일반 Volcano torchrun binding·rank별 생성/활성화·전체 rank 종료/정산, SDK/checkpoint 연결.
- UW-04b/R-04: 실제 사용자 멀티노드 학습과 GPU LWS 추론, 독립 측정/서명·fence·OIDC/HA/ETA/retention 수용.

추적: FR-02/03/07/14/15/16/20/21/24/29/49/50/87, NFR-01/03, UR-02에 대한 부분 구현이다. 원본268개 요구사항의 전체 완료로 환산하지 않는다.

## v0.73 수용 결과와 제한

2026-09-20 실제 새 범위 `gpu-platform-dev-p-user-v073-73fa09bb55`에서 sum/JSON 프로그램 성공, 취소, 시간 초과4건을 수용했다. 실제 CPU 사용량6,250,000 millicore-ms, GPU0, 내부 Credit6,250μC 차감이 일치하고 해당4건의 quota·Credit hold가 모두 반환됐다. Job/Pod/NetworkPolicy 정리, 준비 자원9개404, agent SA token401, 새 DB 정지를 확인했다. 원격 CI·전체 suite·SSD 건강 수용은 아니다. 실측 후 보완한 지연된 첫 활성화 관측의 중지 분기는 합성 회귀로 검증했다.

최초 DNS 이름 조회404는 자원 생성 전 중단했다. 다음 두 범위는 빈 env 값 생략/Job controller resourceVersion 경합 때문에 suspended Job1개씩에서 중단했고 Pod 실행 없이 정리했다. 해당 두 DB의 미확인 반환/회계는 강제로 변경하지 않았다. 실제 실패와 성공 기록을 합쳐 성공률100%로 표시하지 않는다.

기존 프로젝트당 agent1개 제약을 유지하므로 이번 runtime은 전용 프로젝트/agent 구성을 요구한다. CPU/GPU adapter를 한 프로젝트에서 자동 선택하는 다중 scope registry는 후속이다. 사용자 storage/Secret·일반 Volcano 학습·일반 LWS inference·SDK/checkpoint·운영 OIDC/HA/독립 fence는 아직 완료되지 않았다.

별도 **ARCH-01**: 이번 회귀에서 기존 `test_package_import_boundaries` 실패를 확인했다. 변경 전 HEAD와 동일한 domain 모듈7개가 Pydantic을 직접 참조한다. 이번 새 모듈에서 유입된 위반은 아니며 시험을 완화하거나 성공으로 기록하지 않았다. 후속으로 기존 서명/수용 계약 모델을 공용 계약 계층으로 추출하고 호환 import·frozen 자료/서명 바이트·DB 업그레이드를 검증한다.
