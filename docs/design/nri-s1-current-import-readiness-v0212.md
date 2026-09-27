# v0.212 NRI S1 actual import의 current credential·target readiness

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-current-import-readiness-v0212-2026-09-27.json),
[v0.211 한 객체 실행기](nri-s1-secure-import-step-v0211.md)를 함께 본다.

## 목적과 권한 경계

v0.211은 actual 한 객체 실행 경로를 만들었지만 Rancher kubeconfig의 embedded CA/token을 shell이나 stdout에 노출하지
않고 그 입력으로 전달하는 경계가 없었다. 새 `scripts/materialize_nri_s1_pilot_credentials.py`는 owner-only
kubeconfig와 pinned target을 받아 target GET 두 round와 SelfSubjectReview가 성공한 뒤에만 새 mode0700 directory에
CA/token/private receipt를 O_EXCL mode0600으로 쓴다. stdout에는 subject, public CA hash와 receipt hash만 있고 token
원문·base64·hash는 없다. token hash는 tamper 검사용 private receipt에만 있다.

이 단계는 read-only current preflight와 임시 credential custody다. Kubernetes CREATE/DELETE, node image import,
host permission, GPU workload, DB/회계는 수행하지 않았다. H200은 이 source/import 기능 gate의 필수 조건이 아니다.

## materialization 계약

- kubeconfig와 target은 현재 사용자 소유 single-link mode0600 regular file이어야 하며 symlink/exec credential/
  insecure TLS/endpoint·CA·context mismatch를 거절한다.
- output directory는 절대경로의 새 이름이어야 한다. 기존 directory/file을 덮어쓰지 않는다.
- kubeconfig는 inherited descriptor `/proc/self/fd/N`으로만 kubectl에 전달한다. ambient context를 사용하지 않는다.
- cluster/system/trial namespace와 node UID/boot/runtime/Ready를 두 번 GET한 뒤 같은 descriptor의 config와
  SelfSubjectReview를 읽는다. target path가 두 검사 사이 바뀌면 쓰기 전에 닫힌다.
- CA SHA, token bytes/SHA, exact target digest, subject와 identity snapshot digest를 private receipt에 고정한다.
  offline verify는 세 file 외 추가 항목, mode, hash, target drift를 거절한다.
- Rancher token의 만료 시각은 kubeconfig에서 검증할 수 없으므로 `credential_expiry_verified=false`다. actual step은
  매 요청 token을 다시 읽고 current subject/access를 재검사하며 401을 성공으로 바꾸지 않는다.

## 2026-09-27 actual read-only 결과

current target 두 round에서 cluster UID `6ed4093c…91d1`, system/trial namespace UID, workstation1 UID
`cc37d04e…bea2`, boot `b75565e4…177d`, containerd2.2.3-k3s1이 일치했다. current subject는 `user-25cp2`이고
system namespace의 ConfigMap/Secret/NetworkPolicy/Pod create/delete SSAR **8/8 yes**다.

workstation1은 AMD64, Ready, Memory/Disk/PID pressure false, GPU capacity/allocatable1, 현재 Pod GPU request0이다.
current cached helper는 exact digest `c927adbc…029c`다. 기존 privileged toolkit Pod의 read-only `/host`에서
containerd filesystem `/dev/mapper/ubuntu--vg-ubuntu--lv`를 읽은 결과 total156,296,888KiB,
available88,478,308KiB, usage41%였다. Kubernetes ephemeral capacity는156,296,888KiB,
allocatable152,045,612,528다.

RKE2 `bin`은 current data generation으로 향하는 host absolute symlink다. 처음 container namespace의 `/host/.../bin`
경로에서 이를 따라간 조회는 `ctr` 부재로 실패했으며 host 경로 부재로 수용하지 않았다. 같은 existing Pod의 read-only
`chroot /host`에서 plan의 `/var/lib/rancher/rke2/bin/ctr`와 `/run/k3s/containerd/containerd.sock`로 GET-only
`ctr images ls`를 성공시켜 path/socket을 확인했다. exact v0.206 image ref는 아직 없다.

exact gzip은78,337,830 bytes/SHA `b71795f1…20b`, 개발 host current endpoint는10.1.92.1이고 port18766 listener는0이다.
import ConfigMap/Secret/NetworkPolicy/Pod exact 이름도 모두 부재다. actual credential materialize와 offline verify는
subject `user-25cp2`, CA SHA `72bdf0d8…23e3`, private receipt SHA `55130e74…9378`로 성공했다. mode0700/0600을
확인한 뒤 새 임시 parent와 CA/token/receipt를 모두 삭제했고 현재 부재다.

## 검증과 다음 gate

materializer+target probe 집중 **41/41**, NRI/renderer/transfer/materializer/probe 고유 관련 **629/629**이
통과했다(경고2). 전체 suite는 **4,988건 수집만** 했으며 최신 전체 실행은 v0.200의4,867/4,867이다. Ruff/format,
mypy435 source, compileall을 통과했다. 합성 시험과 위 actual GET/SSAR/exec evidence를 구분한다.

다음 actual mutation은 별도 exact 범위다: 새 credential/certificate/plan/attempt, 개발 host10.1.92.1:18766에서
78,337,830-byte gzip을 최대420초 TLS 전송, system namespace의 ConfigMap1+Secret1+NetworkPolicy1+Pod1,
workstation1의 exact ctr File/containerd Socket read-only mount와 containerd image-store import, node content/ref와
no-hostPath non-root smoke, journal UID 역순 cleanup 및 credential 삭제다. runtime restart, old image/content delete/GC,
NRI chmod, GPU, DB/회계는 포함하지 않는다. 이 정확한 node-containerd mutation 승인 전에는 실행하지 않는다.
