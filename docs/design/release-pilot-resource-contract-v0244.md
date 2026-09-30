# v0.244 — 불변 scope v2 자원 계약과 현재 예산 검사

2026-09-30 KST. 구현 전 기준 commit `43a96b0`, source/actual pilot schema062.
[현재 상태](status.md) · [검증 기록](../evidence/release-pilot-resource-contract-v0244-2026-09-30.json).

## 완료 범위와 실제 검증의 경계

v0.243의 각 Pod default2Gi/namespace 전체2Gi 문제를 새 명시 계약으로 수정했다. 계약·컴파일러·placement·dispatch·health,
GET-only 공통 예산 검사, 실패/경쟁/응답 유실/재시작 시험과 v0.244 actual image 반입·제품4개 rollout을 구현·검증했다.
새 v2 scope의 실제11객체 Ready와 현재 UID/spec/default/used 두 라운드 진단도 완료했다. 두 준비 Pod의 임시 저장소 합계는
256MiB이며 namespace2GiB 안에 들어간다. 이 진단의 입력은 준비용 Pod spec이지 실제 사용자 LWS/Pod 실행 증거가 아니다.

새 route RBAC10개 생성은 실행 전 안전 검토에서 차단됐다. 실제 dry-run/create0, 새 user draft/reservation/LWS0이며 우회하지
않았다. 읽기 전용 현재 dependency pin과 local renderer로 정확한 범위를 확인하고 명시 승인을 요청했다. scope worker는
owner 작업 뒤 원래 UID/full-spec/RV CAS로 replicas1/Available1 복귀했다. 기존 v0.243 Unknown 예약/hold1은 보존한다.
실제 two-rank Ready·프로그램 결과·진척/ETA·drain·중앙 정산·GPU/P1·managed/P3는 이 증분에서 수용하지 않았다.

## 역사적 계약 보존과 새 자원 기본값

`user-serving-scope-plan-v1`은 기존 body/JSON/hash를 그대로 유지하고 `pod_defaults`를 금지한다. 고정 IDs/기한의
golden plan SHA `76fdce5a6afced5a50c5a08e27fe1abe35c8666fc35edf866f43197623641a9c`와 이전 commit renderer의
11개 body/plan을 대조했다. 저장 plan 재검증은 실제 contract와 optional defaults를 재렌더해 SHA/path/body까지 비교한다.
SQL migration은 없으며 과거 이력에 defaults를 덧붙이거나 quota를 현장 수정하지 않는다.

새 `user-serving-scope-plan-v2`는 양수 CPU/memory/ephemeral 기본값과 GPU0을 필수로 받는다. bool·음수·0 ephemeral·GPU
기본 주입·두 Pod 합계가 aggregate를 넘는 defaults를 거부한다. ResourceQuota는 aggregate 한도이고 LimitRange는 기존 max와
명시 `default/defaultRequest`를 가진다. Namespace **annotation** `gpu-platform.dev/pod-resources=bounded-v1`로 구분한다.
GPU0 defaults는 GPU 할당/반환 증거가 아니며 실제 GPU intent는 컴파일러에서 별도로 명시한다.

`WorkloadBinding.scope_resource_budget`은 `user-serving-scope-resources-v1`, 정확한 `user-serving` quota/LimitRange UID,
aggregate와 defaults를 고정한다. 제품 baseline pin·2rank·NVIDIA resource 경계를 강제한다. 없으면 JSON에서 제외하므로
기존 runtime/manifest hash와 기존 그룹의 health/UID cleanup을 유지한다. 단, 제품 namespace의 **새 placement**에는 pin이
필수다. 신규 v2 실행에서 계약을 생략해 legacy로 우회하지 못한다.

## 단일 예산 계산기와 현재성

`domain/serving_resource_budget.py`는 기존 read-only 진단의 quantity/default 합산을 추출한 순수 계산기다. 별도 quota/Credit
회계기를 만들지 않는다. 기존 중앙 승인·CAS·멱등성·원자 예약 교체·Credit·감사 경로를 계속 사용한다.

`adapters/serving_scope_resources.py`는 Namespace/scope/owner marker와 두 객체의 UID/deleting/digest/desired spec을 GET한다.
canonical quantity를 엄격한 유한·크기 상한으로 확인하고 정확한 quota9키/LimitRange1개 Container/max/default/defaultRequest를
강제한다. 추가 scopeSelector/min/extended-resource/GPU defaults와 status.hard 불일치·used 누락은 거부한다.
launch에서는 두 rank+현재 used 합계를 검사한다. 다른 dependency/network 조회 뒤 같은 current snapshot을 다시 읽고 변경을
거부한다. API의 최종 quota admission은 여전히 별도이며 GET snapshot을 예약·allocation·fence 권한으로 취급하지 않는다.

컴파일러는 CPU/memory intent와 ephemeral defaults, NVIDIA GPU 실제 intent(또는0)를 requests/limits 모두에 명시한다.
placement는 중앙 prepare/예약 교체 전에 검사하고 dispatch는 기존 journal/단 한 번 POST 전에 다시 검사한다. health는 동일
UID/spec pin을 확인하지만 자신의 두 Pod를 현재 used에 또 더하지 않는다. 권한 재검사/30초 창/기한/Unknown POST no-retry/
UID 조건부 delete/불변 이력을 완화하지 않았다.

## opt-in route 관측 권한

`render_release_pilot_route_rbac.py --resource-budget-reads`는 기본 false다. false의 역사적 manifest/receipt는 동일하다.
true에서 새 실행 namespace의 `resourcequotas/limitranges` 중 **resourceNames=user-serving, verbs=get**만 추가한다.
DNS/controller Role·Binding은 namespace/UID 기반 suffix를 써 기존 Unknown scope의 shared 이름을 덮어쓰지 않는다.
cleanup 도구는 receipt flag를 재렌더하고 기존 durable head/CAS/UID/RV·current owner 검사로 두 변형을 처리한다.

실제 준비 manifest는 Role4·RoleBinding4·ClusterRole1·ClusterRoleBinding1, 합계10개다. ClusterRole은 지정 namespace4,
노드2, Queue1, webhook2의 GET만 허용한다. DNS Service1·controller Deployment4도 이름 제한 GET이다. 제품 route SA 한 UID가
대상이며 scope provisioner에 cluster-wide create를 위임하지 않는다. Secret read·host privilege·node/controller/webhook mutation은
추가하지 않는다. 정확한 RBAC 생성/known-UID cleanup 승인이 확인되기 전 이 manifest를 실행하지 않는다.

## actual image·rollout·scope

offline7 wheel/source511파일 byte 대조, non-root/network0/pip check/schema62 local smoke 뒤 기존400Mi streaming import를
재사용했다. gzip133,960,141 bytes는128Mi 한도에257,587 bytes만 남는다. 다음 artifact가 커지면 한도를 임의 확대하지 말고
기존 dependency 기반 offline rebuild/rebase를 우선한다. 처음 Docker config ID를 FROM으로 사용한 시도는 registry 해석으로
실패했고, 확인한 local v0.243 tag에 `--network=none --pull=false`를 적용한 최종 빌드를 분리해 기록한다.

image config `sha256:63c4f00c2d1e0e1d2b95126d5a961fbaa53549c5698eefa22c22106db9a55f16`, release SHA
`e0aa548dcf8fa484c55e6baffbb70704d3b3d5177ce75b67e62111f82aedd81f`, actual independent index
`sha256:7aee41659ab332ee529c8a35e1a93e6204de04eca42533e4df73a0449f6e5b71`이다. fresh owner/cluster/node UID/boot
확인→dry-run4/4→TLS ACK→terminal import exit0→독립 ref/content→GPU0 smoke exit0→임시5객체 UID cleanup을 완료했다.
첫 terminal 이전 verify는 거부됐으며 같은 import를 재전송하지 않고 terminal 뒤 검증했다. listener는 종료, node image는 보존한다.

동일062→062 Secret 비release bytes 보존과 제품4개 UID/full-spec/RV CAS, dry-run5/5, Ready4/restart0, 멱등 재실행의 추가
Replace0을 검증했다. 이번 DB migration/backup은0이다. public-only OIDC JWKS 회전 뒤 실제 `/api/v1/me`로 operator/user를
CA/hostname 검증 TLS에서 독립 확인했다. 처음 잘못된 `/api/v1/whoami`404는 인증/반환 증거로 세지 않는다.

새 scope `7d0cf8c4-e32b-4472-b027-4be4867be7d2`는 CPU2000m/memory2Gi/GPU0/ephemeral2Gi, defaults250m/256Mi/128Mi/GPU0,
11객체 Ready/revision3다. namespace UID `736beb35-0faa-4e26-98a4-76372e454593`, quota UID
`8f618d48-8a75-44d1-bb86-a386b7751aaa`, LimitRange UID `22f483d2-50b0-4557-8010-649ead9c904d`를 독립 확인했다.
기존 pilot webhook selector를 선택하는 label은 **이 한 namespace**에 UID/RV CAS로 추가했다. 첫 private harness의 marker
label/annotation 혼동은 쓰기 전 실패했으며 수정 뒤 수행했다. baseline과 webhook 설정 자체는 변경하지 않았다.

11:04:31 UTC의 독립 GET/verify-full READ ONLY DB 재검사에서도 제품4개 Ready/restart0/generation 관측 일치,
기존 namespace UID·scope Ready와 배포 revision6 ExecutionUnknown/예약 활성·group ApiAbsent를 확인했다. 예약/hold 각각
Released4/Unknown1, usage/ledger0/schema62이며 새 route10 exact GET404다. 공개 group direct-view를 nested-view로 읽은 첫
private harness 오류는 GET-only에서 중단됐고 응답 형식 보정 뒤 확인했다. API404를 반환 권한으로 해석하지 않았다.
11:18:51 UTC 종료 전 재검사에서도 같은 제품4개 Ready/restart0·old Unknown 보존·새 route10 부재와 실제 새 scope Ready/
revision3·11UID/not-deleting·TTL 현재성을 확인했다. 이 상태는 관측 시점의 증거이며 다음 실행 때 다시 검사한다.

## 시험·보존과 다음 필수 티켓

신규32개 계약/실패/경쟁/재시작 시험, 관련92/92 최종 집중(24.27초), broad 관련213/213을 통과했다. broad 실행 뒤 보정된
route suffix는 최종 role/cleanup20/20 및92개에 포함된다. 최초 잘못된 fixture 테이블2건·stale hash 기대값1건은 시험 입력만
보정 후 재시험했다. sandbox의 loopback 차단으로 focused PostgreSQL setup3오류가 발생한 실행은89통과/3오류이며, 허용된
fresh `/tmp` loopback 환경의 최종92/92와 구분한다. 파일명 오타의 실행 전 exit4도 성공으로 세지 않는다.

전체274파일5,306건은 최종 source를 고정한 sorted-files `[i::4]` 비중복 shard로 각각1,349/1,237/1,247/1,473건 모두 통과했다.
현재 수집/실제 실행/실제 통과는5,306/5,306/5,306, 실패·오류·건너뜀0이고 shard별 경고2다. 각각2,918.71/2,701.57/
2,186.93/2,850.46초이며 중복 집중 시험은 더하지 않는다. 최초 취소 cohort의 부분 통과/중단으로 생긴 SQLite rollback 오류는
전체 성공에 넣지 않는다. Ruff/format824,
제품 mypy438+script5(explicit-package-bases), compileall, OpenAPI와 두 proto snapshot, design268요구/11hash/2,997링크,
원본11 MANIFEST와 diff 검사도 통과했다.
전체 종료 뒤 새 `/tmp` PostgreSQL process/fixture directory·owner proxy directory·이번 API/DB port-forward 잔존은0이다.
SQL001..062/uv.lock/원본11hash·동결45자료·보존35DB·비밀 경계를 유지한다.

다음은 정확한 route RBAC 승인→current TTL/UID/dependency/권한 재검사→fresh actual CPU2rank Ready/peer 결과·전용 공개
진척/ETA·stop/drain/기존 중앙 settlement다. 이 scope TTL이 지난 경우 expired plan을 재사용하지 않는다. 기존 Unknown은
독립 source/allocation/fence와 중앙 경로로만 복구한다. 이어 P1 source 실제 원문/head/ACK·지원 GPU, P2 제한 kubeconfig,
P3 managed backup/restore/RPO/RTO·배포 수용을 끝낸다. 선택 UI나 H200을 필수로 추가하지 않는다.
