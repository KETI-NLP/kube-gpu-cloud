# v0.202 S1 pilot 동적 신원과 node-local observer 이미지

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-live-image-identity-v0202-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 실제 설치 전에 닫혀 있던 두 경계

v0.201 매니페스트는 pilot target의 namespace와 node를 렌더링했지만 실행 이미지 안
`gpu-platform-nri-canary`와 `SourceIdentity`는 과거
`workstation1`/`gpu-platform-source-system1` 주체를 하드코딩했다. 현재 pilot namespace
`gpu-platform-pilot-system-v0201`에 설치하면 올바른 ServiceAccount token도
`InvalidSourceIdentityConfig`에서 거절되는 결함이다. 또한 두 GPU node의 containerd에는 observer
이미지가 없고 개발 host의 기존 이미지는 AMD64 local image·RepoDigest 없음 상태였다.

## target-bound identity

canary CLI에 `--node-name`, `--principal`을 필수로 추가했다. renderer는 v2 target의 exact node와
`system:serviceaccount:<system namespace>:boundary-observer1`을 넣고 reviewer는 두 값을 exact 비교한다.
`SourceIdentity`는 Kubernetes DNS label node와 위 ServiceAccount 형식만 받는다. 이 형식 검사는 권한이
아니다. 실제 시작 때 기존과 같이 현재 token SelfSubjectReview, kube-system cluster UID, exact Node
name/UID/boot/Ready/runtime을 모두 다시 검사한다. 따라서 다른 유효 node·namespace 문자열을 CLI에 넣어도
registration scope, token subject 또는 RBAC가 다르면 outbox 생성과 NRI 연결 전에 닫힌다.

단위시험은 target node/namespace 전달, 잘못된 node·ServiceAccount, reviewer의 node/principal 변조를
검사했다. sandbox 실행은 AF_UNIX bind 제한으로137통과·13실패였으며 제품 판정에서 제외했다. 같은150건을
Unix socket 허용 환경에서 다시 실행해 **150/150 통과**(경고2)했다. 최종 변경을 포함한 NRI 전체31파일은
**486/486 통과**(경고2), format 뒤 직접 변경2파일은 **83/83 통과**했다. Ruff/format760, mypy406,
compileall, OpenAPI와 design check도 통과했다.

## 현재 source image의 무네트워크 빌드

현재 lock과 source에서 first-party wheel4를 다시 만들고 v0.191 보존 dependency wheelhouse에서 현재 agent가
요구하는 wheel10만 이름·version·SHA-256으로 검증해 복사했다. pcre2 Debian patch는 v0.159 검증 이미지의
Docker export layer에서 원문을 복구한 뒤 파일 크기261,352, SHA-256
`81c5502941118a24d47af69a17b8b0b9548d75cc6d72b3eb3fe01047b46fa10e`, package/version/architecture를
재검증했다. `--network none --pull=false` 빌드 결과는 AMD64 image ID
`sha256:62a81e72c39ed345e87f6fa90cd7df3dde112ef3a522fd1afbc442315e87f915`다.

non-root10001, read-only rootfs, no network, capability drop 실행에서 dpkg105·Python15 inventory가 context와
일치하고 canary help에 새 node/principal 옵션이 있음을 확인했다. local Docker `RepoDigests=[]`이므로 registry
pull 또는 multi-arch 수용은 아니다.

## workstation1 반입과 실제 실행 smoke

반입 전 node UID/boot·Ready·pressure와 containerd disk를 재확인했다. 사용 가능84.8GiB, Disk/Memory/PID
pressure는 모두 false였다. 기존 GPU Operator Pod의 host root는 read-only여서 첫 쓰기는 거절됐고 파일은
생기지 않았다. Rancher exec의 큰 stdin과2MiB chunk 전송은 각각 중단·최종 SHA 불일치로 검출해 import하지
않았다.

최종 전송은 비밀 없는 gzip 한 파일만 둔 개발 host 전용 directory와 helper label에만 적용되는
`10.1.92.1/32:18765` 임시 egress NetworkPolicy를 사용했다. 78,630,056 bytes와 SHA-256
`60c9e3e3058d8b40f24858a6fbb8e953138f934c049e6999261a97b09c6f6db7`가 일치한 뒤 import했다. 임시 HTTP
server를 정지하고 NetworkPolicy는 UID precondition으로 삭제했다.

workstation1 RKE2 containerd의 manifest digest는
`sha256:a98c452e4a84432799af50ed5517ee9f040ceb030606874047179c0a22803553`다. exact node-local reference
`local.invalid/gpu-platform-nri-s1@sha256:a98c...3553`를 추가하고 content ready를 확인했다. 이 reference를
사용한 token·hostPath·GPU 없는 non-root/read-only Pod가 `workstation1`에서 exit0했고, 실제 imageID와
node/principal CLI를 확인했다.

transfer/import/smoke Pod3과 임시 egress 정책은 각 기록된 UID 조건으로 삭제했다. 후보 S1 객체와 임시 Pod,
임시 egress는 최종0이다. node-local image reference는 다음 canary를 위해 의도적으로 남겼다. registry pull,
ARM64/GB10 image, image signature·attestation 또는 H200 실행을 증명하지 않는다.

## actual digest admission과 남은 경계

현재 image config ID를 build digest로 쓰는 새 private preflight-only registration을 만들었다. device-plugin Pod
UID를 형식 scope로 사용했으므로 사용자 LWS source나 allocation/fence 권한이 아니다. actual node-local manifest
digest와 동적 node/principal이 포함된8객체를 현재 최소 권한 주체로 다시 server-side Strict dry-run해 **8/8
통과**했다. receipt SHA-256은
`4627a61ea9297fcf40555286131cde276967fda39472ad1047de493443b9e492`이며 후보 객체는0이다.

NRI socket/journal의 owner/mode는 변경하지 않았다. `/run/nri` root:root0700,
`/run/nri/nri.sock` root:root0755, source journal 부재가 그대로여서 UID10001 canary는 아직 설치하지 않았다.
다음 티켓은 실제 user LWS Pod UID·allocation authority와 같은 fresh registration을 만든 뒤, 원래 socket
inode/UID/GID/mode를 고정하고 rollback 가능한 최소 host 접근과 source journal을 준비하는 것이다. 한 번의
receipt-bound canary에서 raw/outbox를 보존·cleanup하고 기존 central observation head/ACK/replay→동일 LWS
usage/release·원장·Credit을 수용한다. H200은 이 기능 경로의 선행 조건이 아니며 H200/ARM64 image와 성능은
별도 수용한다.
