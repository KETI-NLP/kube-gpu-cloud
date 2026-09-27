# v0.227 current NRI image actual import와 CPU 수용

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-current-image-import-v0227-2026-09-28.json),
[v0.226 synchronized socket session](nri-s1-synchronized-socket-session-v0226.md)을 함께 본다.

## 목적과 승인 경계

v0.225가 실제 반입한 v0.206 image에는 v0.226의 ready receipt와 socket-lease coordinator가 없었다. 이번 단계는
현재 `dae6dcb` source로 AMD64 observer image를 network 없이 다시 만들고, 사용자가 명시 승인한 격리 pilot의 임시
Secret dry-run/create, 네 import 객체, `10.1.92.1:18766` TLS 전송, `workstation1` containerd import, ref/content,
CPU smoke와 알려진 UID 정리를 같은 chain으로 수행했다.

runtime restart, 기존 image/content 삭제·GC, NRI socket 연결이나 chmod/chgrp, host journal 생성, GPU workload,
allocation/fence/물리 반환, managed DB·원장·Credit 변경은 하지 않았다. 따라서 이번 결과는 P1-O3/V1/V2 또는 중앙
settlement 수용이 아니다. H200은 image import와 GPU0 CPU smoke의 선행 조건이 아니다.

## current offline image

현재 source에서 wheel4개와 lock에 고정된 dependency10개를 사용했다. pcre2 보안 patch `.deb`는 network에서 다시
받지 않고 이전에 검증한 image layer에서 exact package/version/architecture/byte hash를 복원했다. Docker build는
`--network none --pull=false --platform linux/amd64`였고 결과는 다음과 같다.

- local ref `gpu-platform-nri-s1:local-v0227-synchronized-lease`
- config image ID `sha256:0246588d6e61aa673002609b8df30c6dd9ac18eddc965634cba6a6a7494f0274`
- build context SHA-256 `ba1cee40855613a2c09fe776636db713efa3faaa3832eafcebd12205ea0094cf`
- OS package105, Python package15, rootfs layer10, final inventory7,844, inventory SHA-256
  `fb965291bcd6675647b4045e90d23d7c039b01a45913b8a6cabb4e6ab1d7bb0f`
- non-root/read-only/network none/capability drop/host mount0 runtime import와 새 ready-receipt/coordinator source hash 일치

image/install 계약 **106/106**은 통과했다. 그러나 RepoDigest는 없고 Syft/Grype binary도 없었으므로 registry signature,
완전한 SBOM·license/취약점 수용이나 multi-arch pull 가능성을 새로 증명하지 않았다.

## 실제 전송·import와 독립 검증

owner-private kubeconfig/CA/token과 매 attempt 새 certificate/bearer를 사용했다. current subject `user-25cp2`, cluster·두
namespace·`workstation1` UID/boot, helper UID/imageID와 권한12/12를 mutation 경계에서 다시 확인했다. 비밀 원문이나
비밀 hash는 stdout·문서·Git에 남기지 않았다.

plan `48bfb6ba…c5f4`는 Secret 포함 네 객체 server-side dry-run 4/4 뒤 실제 create됐다. 78,358,690-byte gzip
`e009a4b9…746`을 TLS+bearer로 정확히 한 번 내려받아 receiver hash와 durable ACK를 고정했다. import Pod UID
`3bd26be5-034e-41c1-8175-2f6ec1fdb305`는 Succeeded/Completed/exit0/restart0이었다. 기존 NVIDIA toolkit helper의
read-only `/host` exec는 qualified ref와 OCI index manifest `sha256:4906b08c…0912`, current-platform content ready를
확인했다. verifier는 cluster 객체나 node image를 추가 변경하지 않았다.

## GPU0 CPU smoke와 정리

새 image ID·manifest·target에 묶인 Pod는 strict server dry-run 뒤 실제 생성했다. UID/GID10001, non-root,
read-only root, RuntimeDefault seccomp, capability all drop, privileged/allowPrivilegeEscalation false, SA token·hostPath·
GPU request0 조건이다. Pod UID `de0ecf45-85e1-4a0f-838c-79589e43929c`는 Succeeded/Completed/exit0/restart0,
exact runtime image ID와 단일 marker를 통과했다.

smoke Pod와 import Pod·NetworkPolicy·Secret·ConfigMap은 각 journal의 immutable event-head CAS와 기록된 UID
precondition으로 역순 정리했다. 삭제 응답 직후 아직 보이던 객체는 같은 UID의 후속 부재만 기록하고 DELETE를
재전송하지 않았다. 최종 다섯 이름 부재와 별도로 exact containerd ref/content가 계속 current/ready임을 확인했고,
listener도 남지 않았다. API 404나 Pod 종료는 node image, GPU 또는 회계 반환 근거로 사용하지 않았다.

## 시험과 다음 gate

관련 import/smoke 회귀 **129/129**, image/install 계약 **106/106** 통과, 실패·오류·건너뜀0이며 각각 기존 경고2다.
전체 test는 v0.226과 같은 **5,088건을 수집만** 했고 최신 전체 실행은 v0.224의 **5,070/5,070**이다. 기존35DB,
managed DB와 중앙 회계에는 접촉하지 않았다.

다음 티켓은 current image에 포함된 v0.226 경로를 새 실제 user LWS/source identity에 묶는 것이다. 먼저 exact socket
inode/owner/mode, host journal 경로와 helper 영향을 현재 승인과 대조하고, 별도 승인된 bounded lease에서
Register/Configure/Synchronize ready→즉시 same-inode 원복→raw/head/ACK·Gap/replay/restart를 관측한다. 그 적격
allocation/fence/release 증거만 기존 P1-O3 central usage/release·원장·Credit bridge에 투입한다. 이후 현재 사용 가능한
지원 GPU에서 P1-V2를 수용하며 H200 특정 성능은 별도 호환성 항목으로 남긴다.
