# v0.509 — 동일 사용자 GPU 실행 scope·원래 worker 실제 연결

기준 `c5817e8` / v0.508 / schema062다. 독립 신규 설치/기존 pilot 보존과 P1→P2→P3 첫 배포판 목표를 유지한다.
새 회계·source·native authority profile·DB migration·제품 코드 변경은 없다.
[v459 공식 owner](runtime-independent-scope-v0459.md), [v495 이름 한정 설치](scope-worker-reconcile-access-v0495.md),
[v496 실제 worker](scope-worker-lifetime-pilot-v0496.md)의 정상 경로를 같은 현재 사용자 입력에 적용했다.
[검증 원문 인덱스](../evidence/user-execution-scope-pilot-v0509-2026-10-11.json)를 참조한다.

## 현재 승인과 영향

같은 격리 pilot/필요 검증/동일 범위 반복 승인 생략 요청을 적용했다. GET-only2 승인만으로 다른 권한을 추론한 것이 아니다.
cluster `6ed4093c-ef08-4bab-947c-d60283ac91d1`·현재 owner `user-25cp2`,
제품 namespace `gpu-platform-pilot-release-v0457`/UID `d3d9de5e-9e19-42fb-97f1-72c7bd901433`를 현재 검사했다.
API/DB/worker UID·Ready·두 node UID/boot·원래 helper/container·endpoint도 확인했다.
기존 pilot8의 원래 UID/full spec·Secret data hash는 GET-only로 대조했다. 기존 DB와 보존35DB 접속은 0이다.

기존 프로젝트 `e120bd32-e953-49e1-8c0c-732dcc337f89`의 사용자 Draft
`047288f2-3937-420f-b2e5-b38bdb317454`/revision1·정책2·이미지 원문을 보존했다.
과거 scope2는 Absent이며 신규 설치의 예약/hold/group/원장0을 native gp_api READ ONLY로 확인했다.
새 scope는 과거 Unknown/살아 있는 scope를 우회하거나 새 사용자·프로젝트를 만드는 것이 아니다.

영향은 새 scope 제품 소유 객체11, 같은 이름에 한정된 worker GET/DELETE 정책4,
원래 scope-worker Deployment의 UID/RV/full-spec replica1→0→1이다. 나머지 세 제품 Pod UID는 유지했다.
worker CREATE/bind/escalate/wildcard·Secret/Pod/node 실행 권한·host/runtime/CNI 설정·GPU allocation 변경은 없다.
기존 issuer/key/subject의 1시간 시험 토큰2만 새로 발급했다. 기업 OIDC 제공자 수용은 아니다.

## 실제 생성과 실패 복구

scope `1827ef49-bbf0-4665-8826-0bd7a05005b4`,
namespace `gpu-platform-p-e120bd32-1827ef49bbf0`/UID `aed57e73-fb9a-4b29-8ef0-01a1eed429fb`,
Volcano Queue `gp-serve-1827ef49bbf0`/UID `a24299ea-9ee6-41c5-88f6-344f07977915`다.
자원 상한은 CPU4/메모리8Gi/GPU2/ephemeral2Gi/Pod8/group1이며 기존 per-container 기본값을 유지했다.
두 node 이름 한정·사용자 Secret/PVC/PV 참조0·default-deny·engine8080/product gateway다.

scope TTL은 기존 API 24시간 상한 안의 23시간이다. 만료 `2026-10-11T15:08:20.940314Z`
(한국 `2026-10-12 00:08:20`)를 고정했다. 짧은 준비 반복을 줄이는 운영 승인 수명이지 사용자 프로그램의 60초 제한 연장이 아니다.
성공 기록/짧은 토큰 만료/TTL은 미래 실행·물리 반환 권위가 아니다. 자동 연장이나 만료 후 재사용은 없다.

설치 gpuctl/pinned TLS에서 사용자 plan Forbidden·운영자 plan/replay Planned1·stale revision412를 확인했다.
원래 worker pause CAS는 수용됐지만 첫 GET에는 종료 중인 Pod가 남았다. 이 실패를 부재나 fence로 표시하지 않았다.
**Pod 부재 확인 전에 Apply를 접수한 coordinator 순서 오류**로 종료 중인 worker가 namespace POST를 먼저 처리했다.
CreateRejected·원래 Apply command `32f2b5f1-b164-4852-972a-9ded82230ff2` Failed/revision3을 그대로 보존했다.
이 상태에서 첫 공식 owner prepare도 Problem으로 거절됐다. 객체 생성·계획 원문은 없었다.

원래 worker Pod 부재가 실제 GET으로 확인된 뒤 같은 scope의 정상 revision3 Reconcile API를 호출했다.
Unknown4는 scope 조사의 상태이며 Unknown 예약/Credit/slot을 해제한 것이 아니다.
공식 owner prepare→execute→verify는 새 command `5f3fe571-c1c1-4281-9cd8-36af5486d1c6`를 Done/Ready5로 수용했다.
GET14/POST11/DELETE0·13turns·receipt SHA `3d88bb0914c310f65ef86261a13de2b92e68b61901d6e712a152cf1828ef05f4`다.
새 scope·수동 객체/DB 상태 변경·과거 이력 삭제·guard 완화로 복구하지 않았다.

owner verify 중 한 resume은 같은 coordinator lock으로 intent/CAS 전에 거절됐다.
terminal 확인 후 원래 full spec/replica1을 한 번 복구했다. 명령 유실 상태의 mutation 재전송은 하지 않았다.
원래 Apply 키의 재전송은 새 command 없이 현재 Ready5를 반환했다. 독립 GET이11 observed UID/owner/desired projection을 대조했다.

## 실제 원래 worker와 제한 자격

정상 worker-access 발행·공식 named prepare/execute로 정확 GET/DELETE 권한4를 설치했다.
새 scope 이름/원래 worker namespace/SA/Deployment UID/spec·현재 DB 승인/TTL·11 UID를 각 단계에서 검사했다.
완료 receipt reopen은 POST0/DELETE0·동일 UID/정책이다. 기존 kube-system GET-only2도 원래 UID/정책 그대로다.
권한4는 다음 실행과 정상 scope TTL 정리를 위해 보존했다. 삭제 시험을 반복해 이번 GPU 실행 scope를 소비하지 않았다.
scope 제거 후 남는 cluster 권한은 원래 receipt UID의 공식 named revoke로 정리해야 한다.

실제 executor/workload SA의 600초 TokenRequest2로 native SSR/SSAR15개를 검증했다.
원문은 private stdin·Pod devshm0600만 사용하고 제거했으며 사용자/worker 설정으로 배포하지 않았다.
원래 복구 worker의 현재 projected credential/native TLS SSR도 실제 subject를 확인했다.
scope11 GET·해당 이름 GET/DELETE SSAR22 허용·다른 namespace/create/Secret/node/Pod6 거절이다.
권한 조회는 금지 resource write 시험이나 NetworkPolicy packet enforcement가 아니다.
worker.once/DB 호출·사용자 LWS dispatch·host/native driver/GPU 요청은 이 probe에서 0이다.

gp_api verify-full/password READ ONLY는 초기 Failed+복구 Done command2, planned/apply/reconcile 감사 각1,
원래 plan/apply 멱등 각1·중복0·source4 revision4/불변 등록16·정책1/2·Draft1을 확인했다.
신규 중앙 scope3/object33은 과거 Absent2/object22와 이번 Ready1/object11이다. 예약/group/hold/usage/ledger0이다.
scope 회계와 사용자 GPU 정산을 합치지 않는다. 별도 회계기는 없다.

native DB 운송은 loopback→고정 현재 API exec stdio→신규 DB Service5432 byte passthrough다.
DB가 native TLS/HBA/password를 끝내며 새 TLS terminator/remote listener/HBA 변경·SQL retry는 없다.
owner 자격은 worker/Secret/Pod에 복사하지 않았다. 완료 뒤 원래 relay pidfd에만 SIGTERM·original session terminal0/port closed다.

## 시험·보존·바로 다음 작업

관련5파일 **99 수집/실행/통과**·신규0·244.93초·fail/error/skip0·경고2다.
새 `/tmp` PostgreSQL/FakeKubernetes의 실패/경쟁/재시작 시험이며 실제11 객체/15·28권한 조회와 합산하지 않는다.
이번 전체 수집/실행0·직전531파일14,546은 수집만·installed pytest0이다.
전체 tracked source1448/native70·SQL/lock63·원본11/frozen45/서명 이력·직전 private50 SHA를 보존했다.
related wrapper의 suffix1426은 부분 목록이다. 별도 canonical1448 checkpoint/최종을 직전 고정1448·현재 bytes와 대조했으며 부분 목록을 전체로 보고하지 않는다.
제품4 Deployment UID/spec/Ready1·node/boot/helper/endpoint 유지·개발 v509와 설치 v504/image455를 구분한다.
이번은 실제 control-plane 연결 수용이다. RuntimeClass/placement/engine 입력·actual native startup/GPU/물리 반환/비영 정산·첫 배포판은 미완료다.

**P1-O3 다음 개발·시험:** 이번 Ready scope를 다시 만들거나 지우지 않고 같은 Draft의 현재 placement/engine/RuntimeClass 입력을 연결한다.
실제 group/attempt/Pod UID/full CRI wire와 최초 whole/native startup 조건의 순서를 대조한다.
아직 없는 미래 Pod UID/wire를 fixture로 채우거나 준비 성공을 실행 권위로 삼지 않는다.
완전한 입력의 공식 whole 조합 공급/current source 결속→승인 workstation1 checked 전환/first whole·비소유 packet/조건부 원복이다.
양 arch CNI/실제 NP·지원 GPU/독립 raw/archive/headACK/current/철회/물리 반환·same-user 기존 비영 정산/claim·멀티노드,
같은 설치 P2 사용자/장애·재시작→P3 운영/복구/RC·최종 전체 회귀를 이어간다. 동일 승인 반복/선택 기능/목표 축소0이다.
