# v0.207 current Rancher target와 exact image import 준비

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-current-target-import-v0207-2026-09-27.json),
[v0.206 local image](nri-s1-socket-lease-image-v0206.md)을 함께 본다.

## current transport와 node

기존 v0.201 target은 direct API `https://10.1.92.12:6443`과 당시 CA를 고정하지만, 현재 Cluster Owner
kubeconfig는 Rancher proxy `https://rancher.10.1.92.12.sslip.io/k8s/clusters/local`과 다른 CA를 사용한다.
첫 GET-only probe는 context mismatch, private copy의 context 이름만 고친 두 번째 probe는 endpoint mismatch로
각각 API identity GET 전에 fail-closed했다. 과거 target의 endpoint/CA만 바꿔 정상으로 만들지 않았다.

현재 kubeconfig를 owner-private mode0600 copy로 만들고 endpoint/CA SHA-256, kube-system과 두 전용 namespace,
workstation1을 새 target에 고정했다. 같은 identity를 두 번 GET한 probe가 cluster·namespace·node UID,
boot `b75565e4…177d`, containerd `2.2.3-k3s1`, Ready/schedulable을 확인했다. node는 AMD64, GPU capacity/
allocatable1, 현재 Pod GPU request0, Memory/Disk/PID pressure false다. 이는 allocation/fence나 GPU 반환 증거가 아니다.

기존 NFD와 DCGM container에서 `df`를 실행하려 했으나 두 image 모두 binary가 없어 실패했다. 따라서 fresh numeric
disk free는 수용하지 않았고 DiskPressure=false만 기록한다.

## exact archive와 import 계획

v0.206 exact image ID를 새 owner-private `/tmp` directory에 Docker archive와 deterministic gzip으로 export했다.

- tar: 196,661,760 bytes, SHA-256 `a1569da59fc58a4a7af237eb8da80792ae7876686f69f5f3b6e645322db9c7b8`
- gzip: 78,337,830 bytes, SHA-256 `b71795f158e4fde981a7d904ad2dfe4cf350c2d0b976405632519f67f8abd20b`

제안한 import 객체는 NetworkPolicy1과 Pod1이다. Pod는 workstation1과 cached NVIDIA toolkit image를 고정하고
ServiceAccount token/pull/GPU가 없으며 rootfs read-only, privilege escalation false, capabilities ALL drop다.
host mount는 exact `/var/lib/rancher/rke2/bin/ctr` File read-only와
`/run/k3s/containerd/containerd.sock` Socket read-only뿐이다. archive는 size400Mi `emptyDir`에서 gzip/tar
size·SHA를 모두 확인한 뒤 containerd `k8s.io` namespace에 import한다. runtime restart, old image/reference 삭제,
content GC, `/var/lib` directory mount는 하지 않는다. egress는 helper label에서 개발 host `10.1.92.1/32` TCP18766
한 곳뿐이다.

server-side dry-run은 두 객체를 수용했고 system namespace의 예상 restricted audit/warn(hostPath/root)을 냈다.
실제 create는 실행 정책이 clear HTTP로 노출되는 구체 payload/destination과 containerd mutation의 명시 승인을
요구해 API 호출 전에 거절됐다. 우회하지 않았다. 임시 HTTP server는 종료됐고 port18766 listener 없음,
Pod/NetworkPolicy 조회도 둘 다 absent다. node image와 host 변경은0이다.

## 다음 조건

실제 반입 전에 사용자는 다음 exact 영향을 명시 승인해야 한다: SHA가 위와 같은 78,337,830-byte gzip 한 파일을
개발 host `10.1.92.1:18766`에서 최대420초 제공하고, NetworkPolicy1+Pod1이 exact host ctr/socket을 mount해
workstation1 containerd image store에 import하며, UID 조건으로 두 객체를 삭제한다. 서버는 wildcard 대신
`10.1.92.1`에만 bind하고 전송 직후 종료해야 한다. 이 승인은 socket permission lease helper 승인과 별개다.

승인 뒤에는 import 결과 manifest digest/content ready와 node currentness를 다시 읽고 non-root/no-hostPath smoke를
실행한다. 그 exact digest만 새 LWS/source/admission에 사용한다. 이후 socket lease helper의 별도 exact 승인,
connection→Restored→raw/head/ACK/restart→기존 중앙 settlement가 남는다.
