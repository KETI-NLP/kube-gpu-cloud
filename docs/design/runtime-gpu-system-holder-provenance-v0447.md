# v0.447 — actual GPU 시스템 client 출처와 필수 runtime 호환성 보정

기준/제품 소스 `78035b655151ba7fc86ef82e82fee89ca235a029`/개발447/schema062.
[status](status.md)/[검증](../evidence/runtime-gpu-system-holder-provenance-v0447-2026-10-08.json).
446 구현은 변하지 않았다. actual 제품435/node436은 보존 이력이다.

## 이번 actual 작업

같은 명시 승인된 original workstation1/node/boot/system namespace·toolkit helper/RO host root와 pods/exec 권한을 현재 대조했다.
기존 helper에서 read-only Python node exec2와 Kubernetes 선택 Pod/DaemonSet metadata만 조회했다.
첫 exec는 bounded full host task/FD stat·PID/start/cgroup/executable metadata·선별 NVIDIA VMA metadata다.
둘째는 같은 원래 PID/start/ELF inode와 root-owned nonwritable executable SHA·systemd 선택 속성을 다시 대조했다.
처음 DCGM hash는64MiB 제한으로 null이었다. 둘째는 명시128MiB bounded read로76,755,936byte ELF SHA를 확인했다. 결과를 무시하거나 원문을 덮지 않았다.
Pod의 args/env/Secret과 status termination message는 조회하지 않았다. FD 데이터·process args/environ도 열지 않았다.
executable 경로의 /usr/bin 이름은 신뢰 증명이 아니며 실제 container mount namespace/Pod image digest와 함께 대조했다.

현재 holder3개의 연결은 다음과 같다.

| FD holder | 실제 current 연결 | 아직 증명하지 않은 것 |
| --- | --- | --- |
| NVIDIA device plugin PID7299 | start9404·ELF SHA·Pod f86e872d…·container1592c12f…·image digest·original DaemonSet UID | future lifecycle/명시 TCB·GPU context 반환 |
| DCGM exporter PID7355 | start9452·ELF SHA·Pod987928c0…·containerd37309e0…·image digest·original DaemonSet UID | future lifecycle/명시 TCB·GPU context 반환 |
| nvidia-persistenced PID1366813 | start6388881·ELF SHA·systemd MainPID/InvocationID5701677c…·exact service cgroup·active/running·실제 UID/GID110 | future lifetime/권한·driver all-context 반환 |

plugin/exporter는 current original container ID가 host cgroup에 포함되고 같은 Pod UID→controller DaemonSet UID를 현재 대조했다.
둘 다 Ready이며 restartCount1이다. 과거 재시작이 없었다는 뜻이 아니다.
persistenced는 host mount/PID namespace의 current process이며 root-owned ELF와 unit fragment stat을 대조했다.
systemd User/Group 빈 값은 current process root의 증거가 아니다. /proc의 실제 UID/GID110과 구분한다.

task2,306·FD stat50,085·thread FD references386, race1·unreadable0이다.
참조195:255=81/195:0=204/195:254=1/238:1=50/238:2=50이다.
**스레드별 shared FD table 중복 포함이며 unique FD/process/GPU allocation/job386개가 아니다.** holder process rows는3이다.
선별 /dev/nvidia VMA metadata0은 driver context/DMA·memory mapping 전체0이나 GPU 반환 증명이 아니다.
관측된 positive FD holder만 분류했으며 모든 유형의 GPU workload 부재를 증명하지 않았다.

호스트·서비스·Pod·source/키/Secret·권한/RBAC·root/member BPF·mount·node/network·DB·Unknown/Credit/quota/slot 변경은0이다.
operator/native source 사실·actual GPU launch/fence/반환/정산도 수용하지 않았다.
원래 실제446 snapshot과 현재 node/helper scope가 같고 원래 private437/430 helper definitions의 read-only branch만 사용했다.
actual 원문은 private 보존하며 공개 자료에는 신원/결과/hash만 기록한다.

## 왜 현재 구현 계약과 실제 인프라가 맞지 않는가

현재 DeviceBoundaryPolicy는 protected GPU major 접근을 declared managed parent 밖에서 거절한다.
runtime_gpu_kernel_custody의 first/admission scan은 foreign protected FD를 거절하고 allocation_end.census는 모든 protected FD가 없어야 한다.
따라서 현재 양성 실제 시스템 client3개가 유지되는 이 노드에서 그 gate를 성공했다고 보고할 수 없다.
또 root gate 설치는 이 인프라의 이후 device open에도 영향을 미친다. 단순 collector PID skip으로 kernel 집행과 사실 계약을 어긋나게 만들 수 없다.
이것은 current node/exec 권한 부족이 아니라 **필수 GPU infrastructure 참여/lifetime을 아직 모델링하지 않은 호환성 결함**이다.

NVIDIA persistence daemon은 장치 파일을 열어 driver 상태를 유지하는 용도이며 사용자 CUDA 작업과 같은 개념이 아니다.
[NVIDIA Persistence Daemon](https://docs.nvidia.com/deploy/driver-persistence/persistence-daemon.html).
device plugin은 Kubernetes GPU 자원 노출/health/실행 연동, DCGM exporter는 GPU telemetry 용도다.
[공식 device plugin](https://github.com/NVIDIA/k8s-device-plugin), [공식 DCGM exporter](https://github.com/NVIDIA/dcgm-exporter).
이 일반 목적과 관측된 ELF/Pod/service 신원을 근거로 정상 인프라 호환성 보정이 필요하다고 **추론**한다.
이 문서만으로 실행 중인 binary가 안전하고 미래에 GPU context를 만들지 않는다는 권위나 실제 물리 반환을 승인하지 않는다.

## 다음 필수 구현·시험 — 선택 기능이 아님

원래 설치가 explicit trusted system-service 참여 계약을 공급하고 original kernel/process/cgroup·Pod/container/image/DaemonSet 또는 service invocation을 고정해야 한다.
incoming 사용자 요청/이름/root UID/현재 PID 발견만으로 positive monitor 예외를 만들지 않는다.
root/member 정책과 FD/census 계약을 함께 변경하고 현재 권한/철회·원래 service 수명과 exact custody를 반복 검사한다.
PID/start 재사용·thread/private FD·cgroup 재사용/이동·container/Pod/DaemonSet/image drift·service InvocationID/MainPID 변화·재시작/권한 상실은 fail closed다.
원래 reader에서 future lifetime을 잃으면 새로운 긍정 사실을 만들지 않고 이미 committed된 원문만 보존/재전송한다.
기존 allocation/deadline/fence signed source/journal/outbox와 중앙 UoW usage/release·원장/Credit 경로를 그대로 재사용한다.

시스템 FD와 사용자 allocation 반환은 구분하되 물리 반환은 모든 allocation/context/VMA·부분 반환·driver 현재성의 독립 사실을 요구한다.
FD/VMA 부재·API404·Pod 종료·ACK/TEST를 반환/fence로 해석하지 않는다.
현재 실제 system client를 임의로 정지하거나 GPU reset/모니터 PID whitelist·root 정책 완화를 먼저 하지 않는다.
동일 승인 host 범위는 재질문하지 않는다. 실제 효과 전 affected services와 현재 scope/명시 참여·현재 권한을 대조한다.

그다음 official trusted 최신 install/rollout/current 중앙 적격→same LWS/GPU/전체 반환/비영 정산·멀티노드
→same P2 완전 offline TLS/분리 DB/migrate-owner bootstrap-check/실제 API·CLI·worker
→P3 배포/복구/운영/RC·최종 전체 회귀다. 완료한 holder 출처 점검이나 local raw 생산자를 반복하지 않는다.

## 로컬 시험·보존·기록 수준

제품 소스1,346 hash가446 최종 source pin과 같다. 447은 actual 읽기 전용 증거/문서 증분으로 신규 관련/전체 pytest 실행0이다.
직전446 소스/새 offline prefix 각각1,000 수집/실행/통과, Ruff/format1,182/mypy574와 전체472파일12,462 수집만은 **이전 원래 시험**이다.
새 통과 수로 합산하지 않고 source 불변과 이전 original terminal/hash를 확인한다.
447 문서·OpenAPI·local link/Markdown·public/private 원문/비밀 미노출·정확한 커밋/clean tree를 별도 검증한다.
SQL/lock63·원본11/동결45/native62/history·v446 private83 보존·보존35DB 접촉0이다. 첫 배포판 미완료다.
