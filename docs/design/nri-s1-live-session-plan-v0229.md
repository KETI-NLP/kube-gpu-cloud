# v0.229 fresh LWS source와 one-shot NRI session plan

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-live-session-plan-v0229-2026-09-28.json),
[v0.228 host 영향](nri-s1-current-host-impact-v0228.md)을 함께 본다.

## 목적과 구현

fresh actual user LWS graph에서 source ID와 registration을 먼저 만들고, 이를 현재 target·host-impact receipt·observer
image에 고정한 한 번짜리 session plan으로 연결했다. `nri_live_registration.validate_live_source_bundle`은 binding,
registration, Ed25519 private key의 canonical bytes와 공개키·source/scope 일치를 검증한다. 실제 ServiceAccount
principal이면 registration principal도 정확히 같아야 하며 fixture용 일반 principal을 실제 권한으로 승격하지 않는다.

새 `gpu-platform-nri-s1-live-stage` CLI는 두 경계를 분리한다.

- `source`: 정확한 새 `DirectoryOrCreate` child만 root:root0755에서 UID/GID10001 mode0700으로 바꾸고 source 세 파일과
  session marker를 O_EXCL/fsync mode0600으로 쓴다. socket이나 parent·기존 child는 바꾸지 않는다.
- `identity`: hostPath가 없는 init container에서 projected token/CA를 owner-private emptyDir로 복사한다. Secret/token
  원문이나 hash를 receipt에 남기지 않는다.
- `coordinate`/`gate`: v0.226의 plan/lease/ready/restore journal을 재사용하고, exact source가 Leased이며 아직 결정되지 않은
  동안에만 observer startup을 허용한다. 별도 회계기나 timeout 반환을 만들지 않는다.

renderer는 ServiceAccount, immutable source Secret, 최소 ClusterRole/Binding, direct API egress NetworkPolicy, source-stage
Job, native-sidecar coordinator+non-root observer Pod의 정확한 7객체를 만든다. root container는 staging/coordinator만
담당하고 observer는 UID10001, read-only socket·rootfs, capability ALL drop이다. receipt는 plan을 redaction한 SHA만 보존하고
host/socket/allocation/fence/회계 권한을 모두 false로 둔다.

## actual plan과 current image 수용

actual CPU user LWS 두 rank를 fresh namespace에서 실행해 결과20/20과 GroupReady를 확인했다. source
`53b186f7-b067-4a4c-98cf-47adaf30ff5e`, registration digest `734601a6…ff8d`를 LWS/Pod UID와 current
`workstation1` UID·boot에 묶었고, hold 종료 뒤 생성 객체10개를 known UID로 정리했다. 이 실행은 GPU0이고
accounting/release/execution authority는 false다.

7객체 plan은 current Kubernetes v1.35.5+rke2r2에서 server-side dry-run 7/7을 통과했다. session Pod dry-run에 필요한
exact ServiceAccount 하나만 실제 create하고 UID precondition으로 삭제해 최종 7이름이 모두 absent임을 확인했다. 실제
source-stage Job/session Pod는 만들지 않았고 host child·socket permission·NRI connection은 바꾸지 않았다.

현재 source의 AMD64 image `sha256:7a969201…933c6`을 network/pull 없이 만들고 제한 runtime과 새 CLI를 확인했다. 사용자가
승인한 별도 secure-import lifecycle로 Secret 포함 dry-run4/4, 78,715,229-byte TLS+bearer 전송/ACK, workstation1
containerd import를 수행했다. 독립 helper가 OCI index `sha256:7508f08f…67bb`와 current-platform content ready를 확인했다.
GPU0/no-hostPath CPU smoke는 exit0/restart0/exact config ID/marker를 통과했다. kubelet이 familiar image name을
`docker.io/library/`로 표준화한 실제 차이를 발견해, config ID와 manifest 검사는 유지하면서 정확한 Docker canonical
spelling만 허용하도록 lifecycle을 수정하고 반대 시험을 추가했다.

smoke Pod와 import 네 객체는 각각 기록된 UID와 event-head CAS로 정리했다. 최종 다섯 이름과 18766 listener는 없고,
node image ref/content만 남았다. API absence를 node image, GPU, allocation/fence, Credit/호출 slot 반환으로 해석하지 않는다.

## 검증과 남은 gate

변경 집중/관련 범위를 포함한 전체 NRI+user LWS 목록 **765/765**가 socket 허용 환경에서 통과했다(경고2). 현재 전체
**5,120건은 수집만** 했고 최신 전체 실행은 v0.224의 **5,070/5,070**이다. Ruff check, agent mypy85와 compileall을
통과했다. 실제 image에 들어간 identity source는 repository 파일과 byte hash가 같다. 기존35DB·managed DB·중앙 원장/
Credit에는 접촉하지 않았다.

다음 티켓은 7객체 전체의 durable create/reconcile/known-UID cleanup lifecycle을 구현하고, 새 fresh LWS/source로 다시
render한 뒤 승인 범위 안에서 source child 생성→bounded same-inode socket lease→Register/Configure/Synchronize ready→즉시
원복을 실제 수행하는 것이다. 그 세션의 raw/head/ACK·Gap/replay/restart만 기존 P1-O3 usage/release·원장·Credit bridge에
투입한다. 실제 allocation/fence/전체 반환이 성립한 뒤 현재 지원 GPU로 P1-V2를 검증한다. H200은 이 기능 gate의 선행
조건이 아니며 H200 성능/메모리/NCCL은 해당 노드가 있을 때 별도 수용한다.
