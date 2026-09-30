# v0.243 — owner cleanup, scope baseline 연결과 actual user LWS dispatch

2026-09-30 KST. 구현 전 기준 commit `0f0118a`, source/actual pilot schema062.
[현재 상태](status.md) · [검증 기록](../evidence/release-pilot-scope-baseline-v0243-2026-09-30.json).

## 완료와 미완료의 경계

이 증분은 이전 scope/route의 실제 UID cleanup, 제품 scope의 기본 차단 정책을 사용자 placement/runtime에 연결하는 계약과
실패 시험, bounded streaming image import, actual v0.243 rollout과 **공개 API→제품 worker의 실제 LWS 생성**을 완료했다.
새 두-rank 프로그램은 Ready까지 도달하지 않았다. LimitRange의 기본 임시 저장소가 각 Pod에 전체 namespace 예산을
주입해 worker Pod가 quota로 거절됐고 Volcano gang은 leader1/minMember2 Pending이었다. 이를 판정하는 read-only
resource preflight를 추가해 로컬 실패 시험과 actual 재현을 완료했다. quota/LimitRange 자체를 임의로 수정하지 않았다.

실제 실행 그룹은 `ApiAbsent`, 사용자 배포는 `ExecutionUnknown`이다. Unknown 예약/Credit과 scope/route는 보존한다.
API404, Pending, Pod 종료/부재, GPU0 요청은 allocation/fence 또는 물리 반환 증거가 아니다. 이 결과를 two-rank 사용자
프로그램 실행·진척/ETA·drain·중앙 settlement·GPU/P1·managed DB/P3의 수용으로 표시하지 않는다.

## 이전 owner 객체의 내구 정리

`scripts/cleanup_release_pilot_route_rbac.py`는 기존 renderer receipt/입력을 재렌더해 정확한 10개 privilege body를 확인한다.
현재 owner, cluster UID, product/execution namespace UID와 route SA UID를 모든 쓰기 전 재검사한다. 전체 preflight 뒤
binding부터 제거하고 UID와 resourceVersion을 함께 DELETE precondition으로 사용한다. 응답 유실은 내구 intent를
남겨 GET으로 조사하고, 비동기 deletionTimestamp가 있으면 추가 DELETE하지 않는다. foreign UID/body/subject를 거부한다.
0700/0600 O_EXCL 파일, exclusive flock과 fsync hash-chain의 plan/seq/previous/head를 재검증하며, 완료 receipt를 재실행해도
현재 absence를 다시 읽고 추가 DELETE하지 않는다. 이는 RBAC 정리 도구이지 중앙 정산이나 GPU 반환 권한이 아니다.

actual old route10개를 제거하고 재실행의 추가 DELETE0/head 동일을 확인했다. 같은 UID/RV CAS로 scope worker를 잠시
replicas0으로 정지한 뒤, 공개 API의 현재 승인·revision CAS `:delete`와 기존 owner one-shot으로 old scope11객체를
제거했다. old scope `c1860146-996f-43aa-bd2f-b380ac73e7f2`는 revision3,465,211 `Absent`, 11개 exact GET도404다.
기존 346,522개 이상 command/3,811,839개 이상 event의 불변 이력은 삭제하지 않았다.

## 기본 차단 정책과 사용자 실행의 계약

제품 namespace `gpu-platform-p-*`의 `WorkloadBinding`에는 `scope_baseline_policy`의 `default-deny` 이름과 UID가 필요하다.
legacy `gp-serving-*` binding에서 이 필드가 없으면 JSON에서 제외해 기존 runtime/manifest SHA와 SQL fixture를 보존한다.
제품 범위 밖에 baseline pin을 붙이거나 다른 이름을 사용하면 거부한다. SQL migration은 없다. 공개 OpenAPI 스냅샷에
선택 참조 필드를 반영하고 재생성 일치 검사를 통과했다.

scope의 기존 default-deny 생성 body를 순수 helper로 추출했으며 기존 body/hash는 동일하다. placement는 namespace UID와
scope annotation, provisioning ownership token, baseline UID·owner/digest·deny-all spec을 GET/LIST로 확인하고 중앙 원자
예약 교체 전에 재검사한다. dispatch/health에서는 기존 group isolate 정책과 이 정확한 baseline만 허용한다. selector/rule
확대, 추가 allow policy, pagination, UID/owner/hash/deleting/missing을 거부한다. Kubernetes가 생략하는 빈 ingress/egress는
고정 양방향 policyTypes와 원하는 빈 rule일 때만 정규화한다. 기본 차단을 삭제하거나 정책 list 검사를 완화하지 않았다.

## 기존 승인 범위 내 streaming import와 rollout

gzip130,595,526 bytes와 tar311,040,512 bytes를 동시에 저장하면 기존400Mi ephemeral-storage 한도를 넘는다.
새 shell은 `pipefail`과 별도 command-substitution assignment로 gzip CRC 실패를 전파하고 tar 크기/SHA를 스트리밍으로
검증한다. 검증 뒤 authenticated TLS ACK, compressed 파일 크기/SHA 재검사, stdin containerd import를 수행한다.
tar 파일은 만들지 않는다. download response+gzip의 최대 중복은2×128Mi이고 기존400Mi/host mount/capability/GPU0/node
범위를 유지한다. ACK는 node ref/content나 allocation/fence 증거가 아니며 독립 verifier를 그대로 요구한다.

실제 owner/cluster/node UID·boot/Ready와 system/trial namespace를 새 private credential로 재검사했고 dry-run4/4,
TLS/ACK→import Pod exit0→독립 ref/content→non-root/no-hostPath/GPU0 smoke exit0를 완료했다. 임시5객체는 내구
head/known UID로 정리했고 listener는 종료됐다. import 완료 전 첫 독립 verify 시도는 거부됐으며 terminal 성공 뒤 재검증했다.
node image는 보존한다. 개발 호스트의 Docker artifact 생성과 workstation1의 실제 containerd 반입은 별개 단계다.

image config ID는 `sha256:1bc0f2d327ad0c3835e611a1be724a6abefa1d3ff6bd666d9a6732dd8d29a6c6`,
release SHA는 `40e1bfa5b0d84f7d959f5137c07e9b57abdfa83eafe0b8eb946584e08a7fb737`이다. offline7 wheel, pip check와
local non-root/network0 schema062 smoke를 통과했다. actual import index는
`sha256:aabd7458cae3e0f3096fd883593b477eecf46725dde57e04634fb1d743ddd482`다.

runtime updater는 기존 schema062→062 release 교체도 정확한 이전 SHA로 허용한다. Secret 비release 값은 byte 보존,
제품4개는 기존 UID/RV/full-spec CAS, scope worker만 명시 resume한다. server dry-run5/5 뒤 4개 모두 Ready/restart0,
전체 controller graph/imageID를 검증했고 멱등 재실행에 추가 Replace는 없었다. DB migrate/backup/회계 write는 이번
rollout 도구에서 수행하지 않았다. public-only JWKS를 별도로 회전해 새 operator/user의 공개 TLS 신원도 재검증했다.

## actual 사용자 여정과 실패 증거

새 scope `3e0e441e-06ae-49b1-b412-5f6eefdfaf18`를 공개 OIDC API로 plan/Apply했다. 기존 owner operator가 command
`1e8e63e7-bd6f-423e-b3de-4b131e22abef`의 exact11객체를 Ready로 설치했다. namespace UID는
`1636794b-ff8f-4005-b794-caecca4d6b5d`, Queue UID는 `dbea2320-658e-4657-ab6e-030126d22644`다. 노드2/DNS/
controller4/webhook2 UID·spec hash를 재검사하고 exact route RBAC10개를 dry-run/create했다. dry-run은 JSON List가
아닌 객체별 JSON stream을 출력했으므로 첫 private harness 읽기 오류를 보정했다. 그 실패의 실제 create는0이다.

첫 user draft `da1edf62-60f3-4b0a-8f22-045000b7bed3`는 placement/reserve/prepare까지 성공했으나 route가
`UserServingWebhookChanged`409로 거부됐다. 현재 두 pilot webhook의 namespaceSelector가
`gpu-platform.dev/serving-test=true`를 요구하는데 새 제품 scope에는 없었다. 미발행 중앙 stop으로 group `Stopped`,
reservation 정상 반환을 확인한 뒤 이 **한 namespace**에만 label을 UID/RV CAS로 추가했다. webhook/controller/host
변경은0, 기본 차단은 유지했다. 알려진 미발행 group의 isolate 정책 UID만 조건부 정리했다. 일반 제품 scope에 시험용
label을 자동 넣거나 webhook selector를 넓히지 않았다. 설치 수용에서 현재 selector compatibility를 선행 검사해야 한다.

다음 새 draft `61e2b08c-61a0-472c-99c1-8e4b96739086`는 60초/CPU 전용/GPU0·허용 digest 이미지의 peer 프로그램을 사용했다.
leader는8080을 열고 worker는 peer sum을 수행하도록 구성했다. reserve→prepare→route→start2.51983초, current 권한/CAS,
기존 중앙 quota/Credit 원자 경로를 통과했다. 제품 worker가 group `f97632d5-87c0-469b-a023-6c3edef910ca`의 실제 LWS
UID `9edda53f-bbbf-47e2-9c68-4afb1df64cc4`를 생성했다. leader Pod UID
`859dce2e-8eb1-474c-bbf4-95fbad1ff320`는 nodeName 없는 Pending이었다. worker Pod 생성은 각2Gi default 때문에 전체2Gi
quota를 초과해 거부됐다. actual 프로그램/peer result/GroupReady는0, source allocation evidence도 없다.

승인 기한 뒤 일반 제품 coordinator가 stop/delete를 처리했다. 비동기 DELETE의 불확정 이력을 보존하고 동일 UID 조사로
`ApiAbsent`에 도달했다. 공개 배포는 revision6 `ExecutionUnknown`, reservation_active=true다. 일반 workload GET은
`CoordinatorMismatch`409로 dedicated coordinator 사용을 요구하므로 이를 진척/ETA 성공으로 기록하지 않는다.
Unknown 예약/hold를 임의 SQL·timeout·Pod 부재로 반환하지 않았다. 신규 scope/route는 반환 미확정 그룹 때문에 보존한다.

09:53:37 UTC의 최종 독립 GET에서도 제품4개 Ready/restart0, scope Ready/revision3, group ApiAbsent와 예약 미반환을
확인했다. Unknown scope의 Delete 거절을 실제 요청으로 확인하려던 선택 검사는 안전 검토에서 차단됐다. 요청은 보내지
않았고 GET-only 확인으로 대체했다. 새 scope/route는 그대로 보존하며 권한 거부를 우회하거나 성공 증거로 세지 않는다.

## read-only 예산 검사와 다음 필수 수정

`scripts/preflight_release_pilot_resource_budget.py`는 private scope descriptor의 불변 hash/ownership token과 공개 scope
view/input을 대조하고 정확한 Namespace/ResourceQuota/LimitRange UID/spec·현재 owner·cluster를 두 번 읽는다. API에 저장된
default/defaultRequest와 compiled 두 Pod의 명시 resources를 합산한다. aggregate used+두 rank, per-container max/min,
requests≤limits, 예상하지 않은 GPU/extended-resource default, 미확정 사용량·unbounded·추가 container와 drift를 거부한다.
`two_rank_budget_fits`는 스냅샷 진단일 뿐 reservation/dispatch/allocation/fence/회계 권한이 아니다. GET 외 mutation0이다.

actual에서도4Gi requests/limits 대2Gi quota의 실패를 같은 snapshot SHA로 두 번 재현했다. 다음 필수 티켓은 역사적 scope
plan/body/hash를 바꾸지 않는 **명시적인 새 per-container ephemeral/GPU-default 계약**과 신규 plan/compiler/placement 검증이다.
quota 전체를 한 Pod 기본값으로 사용하지 않고, CPU intent에 GPU가 기본 주입되지 않아야 한다. 현재 Unknown 그룹은 독립
source/allocation/fence 증거와 기존 중앙 경로로만 복구한다. 이후 fresh actual two-rank Ready→진척/ETA→stop/drain→정산,
지원 GPU P1-V2·제한 kubeconfig·managed backup/RPO/RTO/P3를 이어간다. H200이나 선택 UI는 필요하지 않다.

## 시험과 보존

baseline13/13, 관련128/128, cleanup/route17/17, streaming/dry-run/lifecycle69/69, 최종 관련110/110을 실제 실행했다.
뒤에 보강한 preflight27/27은 별도 실행이며 중복 수를 합산하지 않는다. bundle release/kid 기대값 불일치와 preflight fixture의
CPU/memory ceiling 두 입력 오류는 최초 실패/보정/재시험으로 구분한다. 최초 전체4 shard는 source 변경 전 SIGINT로
중단했으므로 전체 성공으로 세지 않는다. 최종 전체272파일5,244건의4 비중복 shard는 각각1,221/1,201/1,483/1,339건
모두 통과했다. 신규1파일27건도 별도 통과해 현재273파일 수집/비중복 실제 통과는5,271/5,271, 실패·오류·건너뜀0이다.
각 shard와 신규 시험의 경고는2개다. 이 구분은 신규 진단 파일 추가 전 시작한 shard에 해당 시험이 들어 있지 않기 때문이다.
최종 집중110/110은7.73초, shard별2,359.85/2,936.49/2,306.01/2,469.75초이며 집중 결과는 전체에 다시 더하지 않는다.
Ruff/format816, 제품 mypy436+변경 script5, compileall, OpenAPI·두 proto, design268요구/11hash/2,993링크와 diff 검사가
통과했다. 최초 OpenAPI 검사 불일치는 선택 baseline 참조를 재생성·검토한 뒤 재검사했다.

SQL001..062/uv.lock/원본11 hash·동결 자료는 수정하지 않는다. 로컬 DB 시험은 새 `/tmp` fixture만 사용한다. 실제 DB는
기존 dedicated pilot schema062이며 managed DB custody/restore/RPO/RTO 수용은 아니다. 비밀·raw credentials·private
artifact는 저장소에 넣지 않는다.
