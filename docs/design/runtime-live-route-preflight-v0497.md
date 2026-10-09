# v0.497 — 두 실제 노드의 CRI·kubelet 경로와 전환 대상 확인

기준 `c08af4b` / v0.496 / schema062다. 직전 실제 named worker 관측·UID 정리는 완료됐고 반복하지 않는다.
이번은 **실제 읽기 전용 진단/다음 설치 입력 규명**이다. 제품 구현·host 활성화·GPU 수용을 완료했다고 표시하지 않는다.
[검증](../evidence/runtime-live-route-preflight-v0497-2026-10-09.json), [상태](status.md).

## 실제 결과

동일 cluster/owner·두 node UID/boot·원래 helper UID/container와 제품4 UID/spec/Ready1을 재검사했다.
kubelet configz의 endpoint는 두 노드 모두 `unix:///run/k3s/containerd/containerd.sock`이다.
`gpu-platform-scoped` RuntimeClass는 현재 없다. 비종료 Pod 표본은 workstation1 30개, spark-6bd6 42개다.
관리/스토리지/기존 pilot Pod도 포함된다. 새 플랫폼 runtime의 시작과 노드 전체 경로 전환을 같은 영향으로 취급하지 않는다.

기존 정확 GPU-toolkit helper의 RO host root에서 실제 containerd 프로세스가 지정한
`/var/lib/rancher/rke2/agent/etc/containerd/config.toml`의 nofollow inode/mode/hash를 읽었다.
진단 PID/start를 실행 신원이나 상속 FD 권위로 채택하지 않았다.
메인 TOML에는 실제 import/default가 빠져 있으므로 현재 정확 ELF의 read-only `config dump`와
원래 endpoint의 `crictl info`(CRI Status)를 별도로 대조했다. 전체 registry/credential 원문은 메모리에서만 처리했다.

- 두 live CRI 응답의 RuntimeReady·NetworkReady는 true다. 실제 CNI/NetworkPolicy packet 격리 수용은 아니다.
- 실제 runtime handlers는 runc/nvidia/nvidia-cdi/runhcs-wcow-process다. default는 runc다.
- 메인 파일의 nvidia BinaryName은 `/usr/local/nvidia/toolkit/nvidia-container-runtime`이지만,
  import2를 반영한 dump와 live 응답은 `/usr/bin/nvidia-container-runtime`이다.
- 실제 CNI binDirs는 `/opt/cni/bin`, confDir는 `/etc/cni/net.d`, maxConfNum은 1이다.
- dump와 live의 runtime/CNI 필드는 일치한다. config dump 단독을 살아 있는 서비스 설정 증거로 쓰지 않았다.

기존 whole frontend의 [domain 선택](../../packages/evidence/src/gpu_platform_evidence/runtime_cri_domains.py)과
[v4 시작 계약](runtime-kubelet-whole-resources-v0486.md)을 함께 검토했다.
scoped 요청은 whole frontend의 원래 execution에 전달하고 비소유 요청만 원래 primary로 전달한다.
따라서 원래 containerd에 scoped runc handler를 추가하는 작업을 다음 필수 작업으로 만들지 않는다.
현재 필요한 연결은 공식 whole frontend의 실제 시작·scoped RuntimeClass·kubelet 경로 전환이다.

## 실제로 좁힌 설치·원복 대상

현재 kubelet은 두 노드 모두 다음 flag만으로 해당 설정 디렉터리를 사용한다.
endpoint를 덮어쓰는 별도 argv flag는 관측되지 않았다.

```text
--config-dir=/var/lib/rancher/rke2/agent/etc/kubelet.conf.d
```

디렉터리는 root/0700, 원래 `00-rke2-defaults.conf`는 root/0600이고,
두 원래 inode/hash와 기존 containerRuntimeEndpoint를 보존했다.
계획된 `99-gpu-platform-pilot.conf`는 두 노드에 아직 없다. 이번에 생성하지 않았다.
다음 공식 installer는 원본 defaults/containerd/NVIDIA 설정을 바꾸지 않는 별도 drop-in의
내구 최초 발행·응답 유실·부분 실패·원래 inode/bytes 조건부 원복을 구현/시험해야 한다.

실제 kubelet 재기동은 원래 pidfd incarnation을 종료한다.
따라서 이전 진단 PID/FD나 재기동 전 listener owner를 다음 startup에 재사용하는 순서는 유효하지 않다.
전환 후 실제 새 원래 kubelet과 살아 있는 연결된 primary를 hold한 동일 승인 creator가
기존 v4의 최초 listener/whole frontend를 시작해야 한다. 기존 leaf 자동 인수/rebind·native 재실행은 하지 않는다.
이 순서의 예상 공백·기존 비소유 Pod pass-through·초기 실패 원복·Owned 불확실성을 구분해 시험해야 한다.

## 승인 대조와 다음 구현

기존 승인된 SYS/mount/GET-only/named worker 범위는 재질문하지 않는다.
이번에 확인한 새 writable 대상은 `/var/lib/rancher/rke2/agent/etc/kubelet.conf.d`로,
이미 승인된 RW `/var/lib/gpu-platform`과 다른 경계다.
private runtime Pod의 추가 SETPCAP·NET_ADMIN·NET_RAW도 아직 적용하지 않았다.
SETPCAP은 bootstrap 권한 축소 후 daemon에 남기지 않는 기존 계약이다.

실제 전환은 한 노드씩, 원래 defaults/containerd/NVIDIA/DB·PVC·기존 pilot 리소스 보존,
정확 단일 drop-in·원래 kubelet pidfd에 한정한 재기동·검증 실패 시 원래 파일만 조건부 원복하는 범위로 좁혀야 한다.
hostNetwork/host network·전체 RKE2/containerd 재시작·다른 workload 삭제를 이 계획에서 승인된 것으로 취급하지 않는다.
해당 새 권한/host 대상·공유 경로 영향은 실제 적용 전에 명시적으로 해소해야 한다.
독립적인 공식 drop-in 발행/원복 구현과 로컬 실패·경쟁·재시작 시험은 외부 승인이 없어도 진행한다.

이어서 fresh original FD·native startup/full packet·effective whole route/RuntimeClass·양 arch CNI/NP,
GPU/독립 raw/archive/head-ACK/재전송/current/철회·물리 반환→same-user LWS 비영 기존 정산/Credit/claim·멀티노드,
같은 설치 P2/P3/RC·최종 고정 전체 회귀가 남았다. 첫 배포판 목표를 축소하지 않는다.

## 검증·보존

이번 pytest 수집/실행/통과는 **0**이며 제품 코드/시험이 바뀌지 않아 문서 검증을 수행한다.
직전 동일 source의 관련149 통과/전체14,259 수집 기록은 v496에 속한다. 이번 시험 수에 가산하지 않는다.
실제 read-only helper exec는 12회다: main2/dump2/첫 live 실패1/nullable parser 실패1/live 성공2/kubelet argv2/drop-in2.
첫 live 조회 wrapper 거절과 다음 options=null parser 오류 원문/driver를 보존했다.
명시 duration/nullable 메타데이터 파싱만 교정했고 제품 guard 완화·서비스 시작/변경0이다.
source1437/native70·SQL/lock63·원본11/frozen45/history·v496 private134 SHA 보존·보존35DB0이다.
private `/tmp/gp497.C6tZKQ80`·0700/600, 비밀 출력/커밋0·DB/GPU/새 Pod/권한/host 변경0이다.
metadata/Status/NetworkReady/진단 PID는 allocation/fence/물리 반환·정산 또는 새로운 runtime authority가 아니다.
