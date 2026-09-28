# v0.233 보정 image actual import와 source Secret 경계

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-fixed-image-import-boundary-v0233-2026-09-28.json),
[v0.232 runtime pin 보정](nri-s1-actual-recovery-runtime-pin-v0232.md)을 함께 본다.

## f4f9516 image build와 actual 수용

current target/subject/node/helper와 NRI socket을 먼저 다시 읽었다. workstation1 UID/boot/runtime은 고정값과 같고 socket은
device26/inode2076240, root:root0755다. f4f9516 source에서 제품 wheel4개를 새로 만들고 현재 lock과 이미 hash 검증된
dependency wheel10개, 고정 pcre2 patch만 fresh context에 넣었다. `--network none --pull=false --platform linux/amd64`
build 결과는 `gpu-platform-nri-s1:local-v0233-runtime-pin`, config ID `sha256:b964c6e7…97f186`이다. OS package105,
Python package15, OCI layer10, final entries7,847과 non-root/read-only/network-none runtime import를 검사했다.

첫 import attempt는 TLS server allowlist를 개발 host `10.1.92.1/32`로 잘못 제한했다. client는 certificate를 검증했지만
실제 workstation1 peer `10.1.92.11`은 HTTP404를 받아 Pod exit1, download/ACK/node import0이었다. 같은 POST를 반복하거나
객체를 입양하지 않고 Pod·NetworkPolicy·Secret·ConfigMap 네 UID를 reverse precondition으로 정리하고 새 attempt를 만들었다.

두 번째 attempt는 새 certificate/bearer/plan/journal과 `10.1.92.11/32` allowlist를 사용했다. Secret 포함 server dry-run4/4,
78,720,759-byte TLS download1, durable ACK, import Pod exit0/restart0을 통과했다. 독립 helper가 exact ref, OCI index
`sha256:7a35ad5b…fed6e`, current-platform content ready를 확인했다. 이어 non-root·read-only·tokenless·hostPath0·GPU0
smoke가 exact imageID/exit0/restart0/marker를 통과했다. smoke1+import4 객체는 기록 UID로 정리했고 고정 이름5개 부재,
listener0, node ref/content 보존을 다시 확인했다. runtime restart/image GC는 하지 않았다.

## fresh LWS/source와 실행 전 승인 경계

새 CPU user LWS는 workstation1 amd64와 spark-6bd6 arm64 두 rank에서 결과20/20, 생성10/정리10, 잔존0으로 끝났다.
source `b1cb7eb7-a31b-4b03-951d-42c2397bdbd5`는 당시 Pod UID, node UID/boot, image build digest와 SA principal에
묶였다. exact session plan7개도 local render/verify했다.

여기서 actual server dry-run/create는 **수행하지 않았다**. import Secret 승인과 달리 session plan의
`02-source-secret.json`은 새 source signing private key를 system namespace에 전송한다. 현재 실행 정책은 이 구체 payload와
destination 승인을 별도로 요구해 action을 거절했다. raw API, 다른 Secret, ConfigMap 또는 기존 source 재사용으로 우회하지
않았다. 따라서 ServiceAccount/Secret/ClusterRole/ClusterRoleBinding/NetworkPolicy/Job/Pod 생성0, host source child0,
socket lease0, NRI connect/raw/head/ACK0이다. local private source/plan material은 증거 digest 기록 뒤 제거하므로 다음 actual은
another fresh LWS/source, credential, plan, attempt로 시작한다.

## 검증과 다음 gate

build/import/smoke/LWS/session-plan 관련 로컬 **322/322**가 socket 허용 환경에서 통과했다(경고2). 전체5,157건은
수집 이력만 있고 최신 전체 실행은 v0.224의5,070/5,070이다. 실제 import/smoke/LWS 증거를 source session 수용이나
allocation/fence/GPU 반환/중앙 정산으로 확대하지 않는다. 보존35DB·managed DB·중앙 usage/release·원장·Credit 변경은0이다.

다음 gate는 새 source signing private key를 exact system namespace Secret으로 server-side dry-run/create하고, 계획된
SA·Secret·ClusterRole·ClusterRoleBinding·NetworkPolicy·source-stage Job·session Pod를 UID lifecycle로 실행하는 명시 승인이다.
그 승인 뒤 fresh session의 Configure/Synchronize, independent same-inode restore, raw/head/ACK·Gap/replay/restart를 먼저
수용한다. 성공한 원문만 기존 P1-O3 중앙 settlement로 보내고 현재 지원 GPU P1-V2, P2, P3 순서로 진행한다.
