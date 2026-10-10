# v0.512 — 새 배치 계약의 실제 제품 공급과 현재 catalog 자격 진단

[현재 상태](status.md)/[검증](../evidence/runtime-product-offline-delivery-v0512-2026-10-11.json).
기준 commit `f1c6a1f`의 제품 payload와 schema062다. 기존 공식 builder/installer/import/rollout/API/CLI를 재사용했다.
제품 코드는 추가 변경하지 않았으며, updater의 검토된 release 목록에 v0.512만 추가했다.
새 회계기·SQL·source/profile·권한 우회는 없다. 같은 승인 범위의 공급을 반복 승인 없이 진행했다.

## 구현·오프라인 검증

기존 readonly hatchling backend로 wheel7을 생성했다. network=none/pull=false로 원래 base를 보존하며
`gpu-platform-pilot-runtime:local-v0512`를 빌드하고 실제 immutable config ID
`sha256:791d1b5cf8a31026c608ff7df948a71c9449bab7f9bce735aec0aed7be0506cb`를 고정했다.
현재 source의 package payload685·SQL/data·frozen lock export와 실제 image/CLI probe를 대조했다.
동일 입력으로 amd64/arm64 whole ELF6·v6 capsule2·각 dependency wheel31을 새로 만들고 로컬 stage를 검증했다.
glibc floor는 AMD2.34/ARM2.27이다. ARM native 실행이나 새 node prefix 설치의 증거가 아니다.
새 coherent prefix는 `/var/lib/gpu-platform/runtime-pilot-1f046952e4b989bd914cb6da5d04ef17`이나 **로컬 준비만** 됐다.
기존 node 설치/current source 결속은 바꾸지 않았다. standalone helper 설치를 반복하지 않는다.

## 실제 공급·실패 복구

실제 owner/cluster·독립 namespace `gpu-platform-pilot-release-v0457`·제품4 UID/RV/full spec·PVC2 UID,
두 node UID/boot/primary endpoint/helper와 RuntimeClass 원래 UID를 먼저 확인했다.
기존 v0235와 보존35DB는 접속·시작·migrate하지 않았다.

TLS/bearer·`10.1.92.1:18766`·receiver `10.1.92.11/32`로 동일 SHA artifact를 공급했다.
첫 시도는 정상 import 종료 확인 전에 조정자가 정리를 시작한 순서 오류였다. 해당 원문/journal/정리 receipt를 보존하며
**정상 import 성공으로 계산하지 않는다.** 원래 native container 조회는 빈 결과여서 종료 증거도 얻지 못했다.
API404·native 관측 누락으로 종료나 GPU 반환을 추정하지 않았다.

현재 native tag의 index/manifest blob SHA와 config ID를 별도 GET으로 검증해 foreign image 덮어쓰기를 배제했다.
그 뒤 같은 SHA content-addressed 이미지의 **비GPU 멱등 import**를 별도 시도로 수행했다.
이는 과거 실행/Unknown/회계 재시도가 아니다. 새 original Pod UID `8e199efa-91e3-4e05-80cf-26031353c773`의
Succeeded/exit0·정확한 완료 marker·native ref/content와 durable TLS ACK를 실제 검증했다.
새 조정자의 정리 단계는 성공 node-import receipt 없이는 진입하지 못하도록 했다.
CPU smoke는 hostPath·GPU·SA token 없이 실제 성공했다. 새/옛 임시 import4와 smoke1은 original UID 조건으로 정리,
image·실패 이력·원문·receipt는 보존했다. 삭제 수용은 GPU 물리 반환 증거가 아니다.

공식 updater의 current 권한·target 재검사·4대상 사전 검증·UID/RV CAS로 release-only Secret1/Deployment4를 업데이트했다.
완료 receipt/reopen·현재 전체 desired-spec hash/Ready1·새 actual Pod/image ID를 확인했다.
DB 역할/DSN·OIDC·TLS·cursor·archive/catalog·PVC2는 보존했다. 새로운 RBAC·host 설정·kubelet signal·source CAS0이다.
원래 scope-worker Deployment UID/SA/권한은 유지되나 full spec/Pod UID는 정상 rollout으로 바뀌었다.
과거 v509 full-spec/Pod-pin receipt를 새 현재 receipt로 편집하거나 그대로 재사용하지 않는다.

## 같은 사용자 배치 게시·현재성 검사의 잔여 원인

새 installed gpuctl/TLS에서 same-user Draft1/정책2/Ready scope5를 읽고 **미래 attempt/deadline 없는** 계약을 확인했다.
scope 만료 `2026-10-11T15:08:20.940314Z`·사용자60초를 연장하지 않았다.
namespace/SA/Queue/default-deny/quota/limit/두 node/RuntimeClass 실제 UID·두 kubelet의 같은 현재 DNS 주소로 게시했다.
profile `db5d581c-7536-4759-9bc3-8c438e9dc0e9`·record `7b91b0ee-b686-4094-93c1-3f253a08dd67`·generation1이다.
정상 게시/같은키 replay 동일·사용자 Forbidden/stale RevisionMismatch/동일키 다른내용 IdempotencyConflict를 확인했다.
Draft1/scope5/정책2/Credit 금액은 불변이다. Credit `as_of` 조회 시간의 변화는 금액 변화가 아니다.
reserve/start/dispatch·실제 group/attempt/Pod·GPU·정산0이다.

**placement-check는 실패했다.** 실제 정상 API 오류는 `ServingScopeUnavailable`이다.
installed catalog의 기존 자격은 `system:serviceaccount:gpu-platform-pilot-release-v0457:gpu-platform-route`였다.
같은 catalog TLS/자격의 native SSR1·정확한 dependency GET10 모두403으로 원인을 확인했다.
Ready scope의 executor와 scope-worker 권한을 이 다른 product-route SA의 권한으로 간주하지 않는다.
owner kubeconfig를 제품에 넣거나 임의 cluster-admin/범용 RBAC를 붙여 해결하지 않았다.
이는 사용자 승인 대기가 아니라 **정상 실행 catalog와 해당 scope 자격 연결의 구현·설치 잔여**다.

## 시험·보존·다음 필수 작업

관련11파일 **472 수집/실행/통과**·신규10·321.33초(JUnit321.208)·fail/error/skip0·경고2다.
전체533파일 **14,598 수집만**, 전수 실행0이다. 새 /tmp PG 종료/fixture 제거·보존35DB0이다.
첫 잘못된 시험 파일명은 exit4/실행0이며 최종 수에 합산하지 않는다.
기본 Go cache read-only와 미지정 offline module cache의 실패/partial을 보존하고
새 출력+private GOCACHE/기존 `/tmp/gp313.SOURCE/go-mod`로 실제 offline6을 빌드했다.
초기 DNS Service 이름 가정·미완성 private 준비의 조기 publish는 실제 API write 전 실패했다.
CPU smoke 삭제 응답 후 부재 관측 전 receipt 거절은 같은 journal로 원래 UID 결과를 재조회했다.
현재 readback의 Credit `as_of`와 Docker 단일 platform-less index 형태만 시험/진단 기대값에서 구분했고 제품 guard는 완화하지 않았다.
source1451 중 updater/test2만 변경·기존1449/native70·SQL/lock63·원본11/frozen45/서명 이력/직전private25 SHA 보존이다.
private `/tmp/gp512.UOC8VvB2`에는 실패와 성공의 원문·현재 입력·intent·terminal·receipt·JUnit·pins를 보존한다.

1. **P1-O3 다음 개발·시험:** 같은 Ready scope의 정상 권한 모델로 API/catalog·사용자 worker의 제한 자격을 연결한다.
   현재 subject/UID/권한·CAS·회전/철회·실패/경쟁/재시작과 위 GET10/placement-check를 실제 재검증한다.
   새 scope/프로젝트나 owner 자격/범용 권한으로 우회하지 않는다. 새 제품 공급/배치 게시를 그대로 반복하지 않는다.
2. 최초 whole startup의 actual Pod UID/full Run/Create 선입력 순서를 authenticated kubelet/중앙 프로그램/opaque 필드와 분리·연결한다.
   미래 wire fixture로 채우지 않는다. 완전한 입력 후 동일 source/current 결속·승인 workstation1 checked 전환/first whole/조건부 원복이다.
3. 지원 GPU·양 arch 실제 CNI/NP·독립 raw/archive/headACK/현재성/철회/물리 반환·same-user 기존 비영 정산·멀티노드.
4. 같은 P2 설치/사용자/복구→P3 운영/장애/RC/최종 전체 회귀. **첫 배포판 미완료**, 선택 기능 추가/종료 조건 축소0이다.
