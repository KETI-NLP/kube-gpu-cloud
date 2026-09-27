# v0.209 NRI S1 exact image의 approval-gated secure import plan

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-secure-import-plan-v0209-2026-09-27.json),
[v0.208 authenticated transfer](nri-s1-authenticated-transfer-v0208.md)를 함께 본다.

## 목적과 권한 경계

v0.208은 exact gzip을 TLS·bearer·receiver hash ACK로 전달할 수 있게 했지만 실제 Kubernetes 객체와 node
containerd 변경은 승인 전이었다. 이번 변경은 그 전송기를 실제 pilot에 연결할 **결정적 4객체 plan**으로 만들고
server-side dry-run까지 수행한다. `scripts/render_nri_s1_secure_import.py` 자체는 cluster create/delete나 node import를
하지 않는다. renderer receipt에도 두 효과를 false로 기록하며 실제 create 전 명시 승인을 요구한다.
전송기와 renderer의 owner-private file 검사는 `scripts/exact_artifact_files.py` 한 구현을 공유한다.

H200은 이 import/source/ACK 기능의 선행 조건이 아니다. 현재 AMD64 `workstation1`에서 P1 기능을 완결하고 H200
driver/NCCL·메모리·성능 수용은 H200 hardware가 있는 환경의 별도 gate로 남긴다.

## 입력·신원·비밀 계약

renderer는 mode0700 parent 아래 mode0600인 current target, 64-lowercase-hex bearer, 단일 PEM RSA2048+
self-signed CA certificate를 읽는다. certificate는 exact endpoint IP SAN, 자기서명, 최대1시간 수명, 실행 시점부터
최소420초 유효해야 한다. endpoint는 RFC1918 IPv4 한 주소/port로 제한한다. target의 cluster/namespace/node UID,
boot ID와 Rancher CA hash, gzip/tar size·SHA, observer image ID/ref를 모든 객체 annotation에 동일하게 고정한다.

cached helper는 tag가 아니라 현재 node에서 읽은
`nvcr.io/nvidia/k8s/container-toolkit@sha256:c927adbc…029c` 자체를 Pod image에 넣고 `imagePullPolicy: Never`를
사용한다. Secret bearer는 immutable Secret의 file projection으로만 전달하며 Pod spec, 다른 세 객체, receipt,
stdout에는 raw/base64 값이 없다. owner-private plan directory의 Secret manifest만 값을 포함하고 actual/dry-run 뒤
key/token/certificate/plan directory를 삭제한다.

## exact 네 객체와 실행 순서

1. immutable ConfigMap1: IP-SAN public CA만 기본 CA bundle file에 read-only subPath mount한다.
2. immutable Secret1: bearer file을 mode0400으로 read-only mount한다.
3. NetworkPolicy1: importer label ingress를 전부 거절하고 egress를 `10.1.92.1/32:18766/TCP` 하나로 제한한다.
4. Pod1: workstation1, deadline420초, SA token/service links/pull/GPU 없음, read-only rootfs/drop ALL/no privilege
   escalation, emptyDir400Mi와 exact host ctr File/containerd Socket 두 read-only mount만 사용한다.

Pod는 gzip download를 최대3회만 시도하고 gzip78,337,830 bytes/SHA와 tar196,661,760 bytes/SHA를 모두 검사한 뒤
authenticated ACK를 보낸다. 그 뒤에만 `ctr --namespace k8s.io images import`와 exact image ref inspect를 수행한다.
runtime restart, 기존 image/reference 삭제, content GC, `/var/lib` directory mount, NRI socket chmod는 없다.
ACK는 전송 수용일 뿐 import 성공을 대신하지 않으며, actual에서는 Pod exit/log·node content/ref를 별도로 읽는다.

NetworkPolicy는 다른 allow policy와 합산될 수 있으므로 dry-run 수용을 data-plane 격리 성공으로 해석하지 않는다.
actual create 전/후 current target과 helper digest를 다시 검사하고, 생성 응답 UID만 cleanup 대상으로 기록해야 한다.

## 검증 결과

집중 **26/26 통과**(경고2). exact object/pin/secret isolation, certificate SAN·자기서명·수명, RFC1918 endpoint,
digest-pinned helper, bounded command/ACK-before-import, exact host mounts, private O_EXCL output, hash receipt, 단순 변조와
receipt hash까지 다시 만든 구조 변조 거절, direct CLI import를 검증했다. transfer/image/release 관련 최종 수치는
**146/146**(경고2), 전체 suite는 **4,958건 수집**만 했고 최신 전체 통과는 v0.200의4,867/4,867이다.
동일146건의 첫 sandbox 실행은 loopback `socket(AF_INET)` 자체가 EPERM이라142통과·4실패했으며 수용에서 제외했다.
로컬 socket 권한 환경에서 같은 node ID146개를 재실행한 결과만 최종 통과로 기록한다.

현재 Rancher API read-only 재검사에서 node/system namespace UID와 boot는 target과 같고 workstation1은
AMD64·Ready, pressure3종 false, GPU capacity/allocatable1이다. cached helper digest도 위 값과 일치했다. 실제
ephemeral certificate/token으로 plan을 만들고 verify한 뒤 server-side dry-run **4/4**가 수용됐다. Pod는 hostPath와
root 때문에 예상 restricted PSA warn을 냈다. dry-run 뒤 exact GET은 객체0, port18766 listener0이었고 private
fixture 전체를 삭제했다. plan hash `f3748a9c…9284`는 이 dry-run의 합성 credential 포함 기록이지 향후 create할
Secret/plan hash가 아니다.

## 다음 단계

남은 첫 단계는 사용자가 승인한 exact 범위에서 새 ephemeral credential/plan을 다시 만들고 4객체를 실제 생성해
TLS transfer→gzip/tar 검증→ACK→containerd import를 실행하는 것이다. 완료 표시는 Pod 성공만 쓰지 않고 node의
exact image ref/content와 fresh no-hostPath non-root observer smoke까지 확인한다. UID 조건으로 네 객체를 정리하고
credential을 삭제한다. 그 digest를 새 CPU LWS/source/admission에 연결한 뒤 socket lease는 별도 exact 승인으로
apply→connection→즉시 Restored를 수행하고 raw/head/ACK/restart를 기존 중앙 settlement에 잇는다.
