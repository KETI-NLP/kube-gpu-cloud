# v0.459 — 독립 설치의 공식 사용자 scope 실제 수용

기준 `935f19f402bb7ba765d038d2f98c879ddc59c06b`/schema062·제품454/image/node455·새 설치457이다.
[실제 증거](../evidence/runtime-independent-scope-v0459-2026-10-08.json)는 기존 공식 CLI/owner/worker를 재사용한 운영 수용이다. 제품/시험 구현·신규 case0이다.
기존 pilot을 보존한 독립 설치 승인을 적용했다. 첫 배포판 전체 완료·actual GPU/LWS 정산 수용은 아니다.

## 새 scope와 승인 영향

scope ID `64f17ede-d18e-42d5-9ec4-382f2f68e2fd`, namespace `gpu-platform-p-e120bd32-64f17eded18e` UID `6d8c4626-4500-4604-a9e7-3f9e8c0c2d8a`다.
Volcano Queue `gp-serve-64f17eded18e` UID `56659bf1-4e7c-4498-95af-2312f8863f6e`다. 신규11개 scope 소유 객체를 만들었다.
namespace/ResourceQuota/LimitRange/default-deny/SA2/namespaced Role·Binding/Queue/지정 node·namespace·Queue read ClusterRole·Binding이다.
v2 aggregate4CPU/8Gi/2GPU/2Gi scratch·Pod8/group1·bounded defaults·12시간 TTL·workstation1/spark-6bd6/외부Secret·PVC참조0이다.
현재 scope Pod0·사용자 program/group/actual GPU requests0이다. default-deny desired spec은 검증했으며 실제 packet 차단 시험은 별도다.

제품 SA에 cluster-wide create를 위임하지 않았다. 현재 cluster-owner kubeconfig는 개발 호스트의 열린 FD/owner-private UDS proxy에만 둔다.
scope 생성 권한은 기존 공식 owner 도구가 DB의 현재 관리자 승인·고정 plan/단일 command/정확한 body/path에 제한해 사용했다.
새 scope-worker1개만 UID/resourceVersion/원래 full spec CAS로 pause/resume했다. 기존 pilot/다른3제품/DB 설정/host/kernel/GPU/CNI 변경0이다.
기존 namespace/Unknown·source437/새 source4·S1·원문·PVC를 adoption/삭제·회수하지 않았다.

## 공식 운영 경로와 실제 증거

1. 기존 시험 issuer/signing key/kid/subject를 유지해 별도0600 1시간 OIDC 토큰을 갱신했다. 제공자 독립 계약이며 외부 production issuer 수용은 아니다.
2. actual installed `gpuctl`/TLS에서 일반 사용자의 scope plan403·운영자 plan/replay·stale revision412를 확인했다.
3. 새 scope-worker를 CAS replica0 후 원래 Pod 부재로 확인하고 Apply command를 enqueue했다. 이 부재는 host fence·GPU 반환 증거가 아니다.
4. 기존 gp_serving_scope_worker DB 역할로 native TLS/password 인증을 확인했다. loopback→현재 신규 API Pod exec stdio→고정 신규 DB Service5432 byte relay다.
   DB가 TLS를 끝내고 실제 workload HBA가 비밀번호를 검증한다. localhost trust·새 terminator/원격 listener/SQL retry/HBA 변경이 아니다.
5. 공식 `run_release_pilot_scope_operator.py prepare→execute→verify`의 단일 command `f2a327b9-e59a-4022-ad4a-5e4dc767d2fa`가 accepted/Done/Ready3이다.
   exact11 POST/12 GET/DELETE0·owner receipt SHA `6e1c98c31c05487b25305ecbaec17ce5664a75ef3ce41b157fadc1ebb926d791`다.
6. 독립 GET은 기존 render/plan_digest·각 desired projection/owner·11 observed UID를 비교했다. Kubernetes resource quantity 정규화/default-deny 빈 배열 생략의 기존 계약을 유지했다.
7. scope-worker 원래 full spec/replica1을 CAS 복구했다. 새 Pod `8d6b1fad-3953-4b52-a7c9-f72a585e11fd` Ready/restart0·나머지3제품 Pod UID 불변이다.
8. actual worker 재시작 뒤 동일 plan/apply 요청이 현재 Ready revision3을 반환했다. 새 command·scope audit/idempotency 중복0이다.

## 실제 제한 자격과 권한 검증

Rancher `--as`의 기대 차이는 실제 서비스 계정 인증 증거로 쓰지 않았다. native CA와 새 scope SA의600초 TokenRequest를 사용했다.
actual SelfSubjectReview가 두 계정의 현재 subject를 확인했고 SelfSubjectAccessReview15개가 실행 권한의 허용/거절을 검증했다.
executor는 scope namespace의 LWS create/delete·Pod read, 정확한 두 node/Queue read를 가진다.
Pod create/exec·Secret read·namespace list·foreign node/Queue는 deny다. workload 계정은 LWS/Pod/node 실행 권한이 없다. 표준 self-review/discovery 권한의 부재까지 주장하지 않는다.
새 grant를 더하지 않고 공식11객체가 준 실제 제한 권한을 검증했다. 이 토큰을 사용자/worker transport로 발급·재사용하지 않았다.

첫 private native-client constructor 차이 전에 토큰2가 발급됐으나 native 검증은0이었다. 보정 후 별도600초 토큰2를 발급해 실제15개를 검증했다.
원문은 memory/stdin/임시 devshm0600뿐이고 finally 제거했다. first2를 재사용하거나 성공 토큰 수로 합산하지 않는다.
짧은 만료·명시 철회·token 발급·scope Ready는 native allocation/fence/deadline/physical 권위나 GPU 반환 증거가 아니다.

## 보존·실패·시험

새 중앙 native TLS READ ONLY에서 scope1/object11/Apply Done1·audit/idempotency 각2·중복0·source1+3 유지다.
workload/group/hold/reservation/session/snapshot/fact/usage/ledger0이다. 별도 accountant·SQL DML coordinator·native driver·observer는 없다.
old 중앙 직전 committed11:40:55→이번11:58:50 UTC 공통 집계 동일·Unknown 예약/hold1·usage/ledger0이다. 전체 DB 모든 행 불변은 주장하지 않는다.
기존8자원의 UID/full spec·Secret data·두 node/boot/helper·source4377파일/새 source28파일 hash를 보존했다.
원래 relay PID379962에만 SIGTERM을 보냈다. original session29681 terminal0·process/listener 부재·owner proxy/dir0이다. user workload/host/GPU 신호0·scope/source/PVC 삭제0이다.

private preflight의 None 인자/import 경로, descriptor의 desired_body 부재, Rancher impersonation 기대, native constructor, 제한환경 socket 거절은 실패 terminal로 별도 기록했다.
기존 render/공식 HTTPS/native credential 계약으로 보정했다. 실패를 제품/GPU 고장이나 successful native execution으로 해석하지 않는다.
관련4파일 **65 수집/실행/통과**, 신규0·fail/error/skip0·새 /tmp PG/Fake Kubernetes다. 실제15권한/11객체/CLI 수용과 pytest는 합산하지 않는다.
이번 전체 수집/실행·installed pytest0·직전12,908은 전체 수집만이다. SQL/lock63/원본11/frozen45/native62/history/458 private106·고정source1,369 보존·보존35DB0이다.

## 바로 다음 필수 단계

signed first host bootstrap/pre-CID 원래 creator/native pre-pin·v3를 이 scope/독립 source custody와 연결한다. historical live S1/source437/owner를 adopt하지 않는다.
같은 scope의 실제 multiarch image/argv·허용 자원/저장소/current policy·placement/route/group-network→actual root/member/GPU·실제 원문/head-ACK/현재성·철회/재시작/VMM/DMA/부분·전체 반환이 남아 있다.
같은 LWS의 비영 기존 중앙 정산/normal claim CAS·두 노드 학습/추론/진척·ETA/중지/drain→same P2 전체 사용자/실패·재시작→P3 복구/운영/RPO/RTO/RC·고정 전체 회귀다.
현재 TTL/권한/원래 UID를 다시 확인하며 만료·Unknown을 새 scope/source/SQL로 우회하지 않는다. 완료한 설치/키/scope 생성은 반복하지 않는다. 첫 배포판 미완료다.
