# v0.204 실제 LWS source binding과 fail-closed NRI handoff

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-live-lws-binding-v0204-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 구현 결과

`nri_live_registration.py`는 현재 cluster/node/namespace/LWS/두 Pod를 하나의 source에 묶는다. namespace와
LWS UID/generation, node UID/boot/runtime/Ready, rank0·1 Pod UID/node/label/Running, engine container
ID/Ready를 등록 직전에 다시 읽고 exact match가 아니면 source directory를 만들지 않는다. 등록 directory는 새
절대 경로·0700, binding/registration/Ed25519 private key는 O_EXCL·fsync·0600이다. registration capability는
`runtime_events`뿐이고 binding과 반환값 모두 accounting/release/execution을 false로 고정한다.

실제 LWS runner에는 이 handoff와 bounded hold를 연결했다. hold 동안 worker가 먼저 끝나 Pod가 재생성되는 첫
실패를 발견해 worker keepalive, allocation limit, deadline, route expiry를 같은 bounded 값으로 연장했다. 합성
Pod UID를 allocation/fence 권한으로 승격하지 않으며 admission과 canary가 node·Pod currentness를 각각 다시
검사한다.

Kubernetes DELETE의 정상 200/202 응답은 `Status`가 아니라 deletionTimestamp가 있는 삭제 원 객체일 수도 있다.
S1 delete journal은 이제 operation의 API version/kind/name/namespace/UID와 deletionTimestamp가 모두 일치하는
bounded 원 객체만 reply로 보존한다. 다른 UID·이름·namespace·kind·API version, 204 body와 재생성 객체는 계속
Unknown으로 닫힌다. reply가 정상이어도 child/host absence나 GPU 반환·회계 해제를 뜻하지 않는다.

## 실제 클러스터 결과

세 번째 fresh 실행 `v0204c`는 H200을 사용하지 않고 새 user LWS를 두 rank에서 실행했다. 이 실행은 source를
만든 뒤 hold 중 별도 live GET으로 namespace 생존, LWS UID/generation/Available과 두 Pod
UID/node/label/Running/container ID를 다시 대조했다. 위 `current_lws_snapshot`을 runner에 연결한 최종 코드 자체를
새 네 번째 live LWS로 재실행한 것은 아니며 그 경계는 로컬 실패 시험으로 검증했다. namespace
`gp-serving-user-77420b9232`, LWS UID `32ad2085…3097`, workstation1 Pod UID `d475b6c4…1f8`,
spark-6bd6 Pod UID `4541687d…71f8`를 재조회한 뒤 source `50fd285e…85a3`를 만들었다. registration SHA-256은
`19dd3c10…1d98`, binding SHA-256은 `2096e71f…9f6`이다. 만료된 이전 SA token의 첫 호출은 401로 object write
전에 끝났고, 새 1시간 token·새 attempt로 S1 Strict dry-run 8/8과 receipt
`6dd8aa25…c524`를 얻었다.

다음 host 단계는 실행되지 않았다. exact source directory와 `/run/nri/nri.sock`만 마운트하는 root helper가
CHOWN/DAC_OVERRIDE/FOWNER로 source owner를 UID10001로 만들고 socket을 일시 `root:10001 0770`으로 바꾸려는
영향 때문에 실행 정책이 구체적 사용자 승인을 요구해 create 전에 거절했다. 우회하지 않았고 helper·NetworkPolicy·
S1 후보 객체는0이다. LWS 실행기가 만든 객체10개는 UID 조건으로 정리되어 namespace/Queue/LWS/Pod 잔존0,
token 재조회401이다.

그 전 `v0204b` 실제 canary 시도에서는 observer가 DNS와 direct API egress를 통과하고 source outbox와 단일
attempt marker를 만들었지만, root:root0755 NRI socket에 UID10001이 connect할 write 권한이 없어 batch0에서
fail-closed했다. source를 재사용하지 않았고 후보8개·임시 egress·secret 파일은 UID/exact-path로 정리했다.
socket owner/mode/inode와 containerd는 변경하지 않았다. 이 실패에서 삭제 원 객체 응답 호환성 결함을 발견했다.

## 시험과 미완료 조건

집중 currentness/registration/delete/canary/review **129/129**, 전체 NRI와 user LWS compiler/runtime 관련
**597/597 통과**(경고2)했다. 제한 sandbox의 선행 실행은 Unix socket `Operation not permitted`로
522통과·42실패·setup error32여서 제품 판정에서 제외했고, socket 허용 환경에서 같은 관련 범위를 재실행했다.
최신 전체 수집은4,905건이며 전체 suite를 이번 변경 뒤 실행한 것은 아니다.

현재 완료된 것은 actual fresh live graph의 사후 currentness 대조→비권한 source material과 admission, 그리고 다음
실행을 위한 registration 직전 currentness 코드까지다. 실제 NRI raw batch/head/ACK/replay,
current allocation/fence, physical release, 기존 usage/release·원장·Credit settlement, GPU 실행은 미완료다.
다음 실행은 새 LWS/source/attempt로 socket의 device/inode/uid/gid/mode를 고정하고, 승인된 제한 helper로
`root:10001 0770`을 적용한 뒤 첫 connection 직후 같은 inode를 원래 `root:root 0755`로 복원한다. 그 다음 단일
outbox의 raw/head/ACK/restart를 기존 중앙 ingest/settlement에만 연결한다. H200은 이 단계의 필수 조건이 아니다.
