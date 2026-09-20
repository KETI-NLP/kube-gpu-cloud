# workstation1 역할·디스크·워커 재등록 인계

## 2026-09-21 재관측 및 제한된 CPU 학습

[환경 GET](../evidence/storage-readiness-2026-09-21-v081.json)에서 workstation1·spark-6bd6의 기존 UID·Ready/압력 없음·schedulable, 네 controller Ready를 확인했다. workstation1은 워커이며 workstation2는 control-plane/etcd·cordon 상태다. [CPU 사용자 학습](user-training-live-validation.md)의 최종 두 시나리오는 양 worker에서 수치·보고·회계까지 통과했고 시험 자원은 회수됐다. 앞선 실행 한 건의 native DeadlineExceeded도 별도 기록했다.

Longhorn RequiredPackages/NFS/KernelModules 경고는 남고 PV0이다. 이 결과는 SSD I/O 오류 해소·CSI mount/내구성·장시간 GPU 수용의 증거가 아니다. host 수정·재설치·볼륨 생성은 실행하지 않았다.

## 2026-09-20 현재 상태 재조회

15:47 KST에 [읽기 전용 관측](../evidence/workstation1-readonly-2026-09-20.json)을 갱신했다. workstation1은 Ready=True·DiskPressure=False·schedulable이며 GPU allocatable1이다(미사용 GPU1이라는 뜻은 아니다). root/image filesystem은 약149GiB 중85GiB가 남는다. 해당 노드 Pod23개 중18개 Running/5개 Succeeded, Volcano/LWS controller4개는 Ready이며 restart count0이다. node UID는 기존과 같다.

**모든 테스트에 활용 불가능한 상태로 단정하지 않는다.** 현재 작동 중이므로 제한된 폐기 가능한 기능/smoke 시험을 검토할 수 있다. 다만 이번에는 새 작업을 실행하지 않았고 SMART/최근 커널 I/O 오류를 조회하지 않았다. 과거 UNC·Medium Error·ext4 실패가 해결됐다는 근거는 아직 없으므로 장시간 GPU·대량 I/O·저장 무결성 수용에는 추가 건강 확인이 필요하다. 재설치를 모든 로컬 개발/가벼운 시험의 일괄 선행 조건으로 취급하지 않는다. 아래 9월19일 기록과 실제 GPU 수용 기준은 이 구분으로 읽는다.

2026-09-19. [읽기 관측 JSON](../evidence/cluster-roles-2026-09-19.json). 개발 저장소는 `san-Precision-5820-Tower`의 `/home/san/backup/gpu_platform/platform`이며 아래 실행 클러스터와 다르다. 사용자는 시간이 될 때 workstation1을 재설치할 예정이라고 했다. 이번에는 조회만 했으며 drain·삭제·재설치·디스크 변경을 실행하지 않았다.

## 실제 역할

2026-09-19 02:22:36 UTC(11:22:36 KST), 사용자 제공 kubeconfig의 `local` context에서 Kubernetes GET으로 확인했다. 세 노드 모두 당시 Ready=True, RKE2 `v1.35.5+rke2r2`다. Ready는 디스크 건강 증거가 아니다.

| 노드 | 현재 역할 근거 | 판정 |
|---|---|---|
| workstation1 | control-plane/etcd 역할 label 없음; 해당 control-plane Pod 없음 | 워커 |
| spark-6bd6 | control-plane/etcd 역할 label 없음; 해당 control-plane Pod 없음 | 워커; Rancher 본체 Pod 3개 실행 중 |
| workstation2 | control-plane·etcd label; kube-apiserver, etcd, kube-controller-manager, kube-scheduler Pod 모두 이 노드에서 Running | 현재 관측상 단일 control-plane·etcd 노드 |

workstation1을 재설치하는 것은 control-plane을 재설치하는 작업이 아니다. **workstation2의 etcd/control-plane은 보존한다.** 현재 workstation2에는 unschedulable NoSchedule taint가 있어 컨트롤러가 자동으로 이 노드로 옮겨갈 것이라고 가정하지 않는다.

## 재설치 전 남은 확인

workstation1에는 Volcano scheduler·controllers·admission과 LWS controller가 실행 중이다. GPU Operator·CNI·kube-proxy·DNS·ingress·Longhorn 구성요소도 있다. 02:30:51 UTC 추가 조회에서 컨트롤러4개 모두 replica1/Ready1, `kubernetes.io/hostname=workstation1`과 `kubernetes.io/arch=amd64` selector, toleration 없음, 해당 두 namespace의 PDB0을 확인했다. **자동으로 다른 노드에 재배치되지 않는다.** 새 GPU 작업을 제출하지 않고 재설치 직전에 다시 점검한다. 가용성을 유지하려면 대체 노드의 자원/아키텍처/taint를 검증하고 고정 배치를 변경한 뒤 실제 기동을 확인해야 한다. 또는 사용자가 유지보수 중단을 감수하고 worker 재가입 후 복구할 수 있다. 단일 control-plane인 workstation2의 전역 scheduling 제한을 임의 해제하지 않는다. 이번 관측은 이동 성공 시험이 아니다.

Kubernetes PV 0개, Longhorn volume 0개, replica 0개를 확인했다. workstation1의 Longhorn disk는 `/var/lib/longhorn/`이며 scheduling 허용 상태다. 현재 관리되는 영구 볼륨은 없지만 임의 hostPath·OS 파일·사용자 파일이 없다는 증거는 아니다. 사용자는 백업할 중요한 데이터가 없다고 설명했으며 실제 파일 전수 검사는 하지 않았다. `/dev/sdb`의 NTFS `storage` 디스크는 별개로 두고 포맷 대상으로 추정하지 않는다.

## 공간 부족에서 디스크 건강 문제로 변경된 gate

v0.61의 약3.69GiB 시험 기준 부족은 과거 관측이다. 사용자가 root LV를 100→500GiB로 늘리는 동안 ext4 확장이 실패했다. 사용자 제공 후속 출력은 LV500GiB, `df` filesystem150G/여유85G다. 커널에는 `/dev/sda`의 UNC·Medium Error·unrecovered read error와 ext4 resize I/O failure가 있다. **단순 공간 부족이 해소됐다고 GPU 시험을 재개하지 않는다.** 새 SMART 실측은 없으며 읽기 오류 원인이 해결됐다는 증거도 없다. OS 재설치/포맷 자체를 SSD 매체 오류 해결로 취급하지 않는다.

## 재등록 후 개발 재개 기준

1. 사용자가 디스크 점검/교체·OS 재설치 범위와 컨트롤러 이전 또는 유지보수 중단을 정한 후 실제 worker 제거·재가입 절차를 별도로 수행한다. 이번 작업에서 실행하지 않았다.
2. 원래 클러스터에 worker로 재가입했는지, control-plane/etcd가 workstation2에 유지되는지 다시 확인한다. GPU driver/toolkit/device plugin·네트워크·시각·스토리지·Volcano/LWS 가용성을 실제 관측한다.
3. 기존 workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`는 재가입 후 다시 확인한다. 이름이 같다는 이유로 신뢰하지 않는다. 새 UID가 생기면 고정 실행 profile·preflight·증거 binding을 새 검토로 갱신한다. 기존 시험 증거나 과거 Unknown을 새 노드에 소급 연결하지 않는다.
4. 디스크 I/O 오류 해소 근거와 filesystem/image filesystem 여유를 다시 검증하고, 새로운 작업 directory에서 R-04b-GPU preflight를 실행한다. 두 노드 모델·rank·추론·복구의 실제 수용은 그 뒤다.

로컬 Python API/CLI·정책·회계·DB·모의 엔진 시험은 이 작업을 기다리지 않고 진행한다. 사용자에게 노드 복구를 위해 개발 저장소를 다시 만들도록 요구할 이유는 없다.
