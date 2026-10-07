# v0.412 승인된 전용 host-lifetime bpffs 실제 설치

기준 `d41ac390f82530534de48306d653832e0f51c23b`/schema062.
[최신 상태](status.md)/[검증](../evidence/runtime-link-mount-v0412-2026-10-07.json).

## 계약과 영향

`gpu_platform_agent.runtime_link_mount`는 stdlib-only bootstrap이다. wheel의 `python -m` 또는
독립 SHA로 고정한 배포 파일로 실행하며 새 console entrypoint/DB/key/journal/회계기를 만들지 않는다.
이미 설치된 runtime-pilot capsule 및 shared `/sys/fs/bpf`를 수정하지 않는다.
새 전용 `/var/lib/gpu-platform/runtime-link-pins-v0412/original`을 기존 승인 parent 아래에 설치한다.
spark에는 runtime-pilot 설치도 아직 없으므로 그 prefix를 mount scaffold로 먼저 만들지 않는다.

입력은 운영자가 독립 API/host 읽기로 고정한 cluster/node UID·boot·PID1 birth/ELF/user+mount namespace·
parent inode다. tenant API 입력이나 독립 allocation/fence 권위가 아니다. uid/gid/euid/egid0,
원래 user namespace와 CHROOT/PTRACE/ADMIN effective mask를 요구한다. held PID1 pidfd 생존,
같은 actor/원문 digest, PID1 및 nofollow ancestor/parent inode를 느린 IO 전후 대조한다.
의도적인 `/proc/1/root` kernel magic-link로 승인 parent의 원래 FD를 열며 caller symlink는 받지 않는다.
CAP_SYS_ADMIN으로 host mount namespace에 들어가는 동안에도 쓰기는 고정 parent의 새 하위 경로뿐이다.
host 전체에 쓰는 일반 observer/임의 경로 API를 제공하지 않는다. privileged root 호스트 관리자를
비협조적 공격자로부터 격리하는 보안 경계나 tenant 실행 권한으로 이 설치기를 해석하지 않는다.

namespace 진입과 actor 원복을 **파일 생성 전에** probe한다. 이름은 `mkdir`로 배타 생성하고
parent/original directory를 fsync한다. 이후 held original directory FD에만 bpffs를 한 번 mount한다.
flags는 nosuid/nodev/noexec, root는0700(sticky 허용), `original` child는 정확히 root0700이다.
새 mount는 PID1 host namespace에 남고 actor는 원래 mount namespace로 돌아온다.
mount-ID·filesystem magic·root/private inode·부모를 다시 대조하고, 느린 IO 뒤 전체 경로를 재연다.

기존 경로/부분 출력/실패는 채택·제거·자동 재시도하지 않는다. 운영 caller는 독립 original intent와 응답을
보존하고 CLI 응답 유실 뒤 새 process로 재시도하지 않는다. instance의 attempted는 deny-only이며,
생성된 이름은 process 소실 뒤에도 남는다. 파일 생성 전 거절만으로 새 영속 intent store를 만들지는 않는다.
filesystem effect 뒤 오류는 계속
Unknown이며 외부 원문을 보존한다. receipt와 독립 SHA 입력으로 하는 `check`는 읽기 검증만 한다.
결과 세 allocation/physical-release/settlement bool은 항상 false다. 설치 metadata는 기존 runtime의
signed Program/Ready/pin·현재 중앙 Owned·S1 Intent/Result/CAS를 대신하지 않는다.
GPU release·usage·원장·Credit/예약/Unknown/slot 경로는 수정하지 않았다.

## 실제 pilot 결과와 첫 실패 보존

2026-10-07, 기존 system namespace UID `1d01e9a3-f032-4b42-bdb7-26fa31961818`,
workstation1 node UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`,
boot `b75565e4-29cf-4559-a17b-90371d0f177d`, kernel6.8.0-134-generic을 effect 전 대조했다.
기존 parent device64512/inode1851363/root0755, runtime-pilot inode1863060/root0700을 보존했다.
두 신규 Pod는 cached image350/Never pull, SA token off, no hostNetwork/GPU, readOnlyRootFilesystem,
seccomp RuntimeDefault, AppArmor Unconfined, RO host root/RW platform-parent로 server dry-run 수용됐다.
RBAC/Secret/DB/노드 runtime/CNI/다른 GPU FD 소유자는 변경하지 않았다.

첫 Pod `f4cbf830-84c9-432f-8bd0-397d9ffe0d24`는 승인된 SYS_CHROOT를 잘못 제외한 설정이었다.
첫 시도 exit1/Unknown을 보존했고 unversioned `runtime-link-pins` root0700/inode1868683이 남았다.
읽기 표본에서 mount/private child는 관측되지 않았지만 이를 Known 무효과나 재시도 권위로 승격하지 않았다.
별도 actor-only namespace probe는 setns EPERM을 반환했고 원래 namespace는 유지됐다.
[Linux setns 문서](https://man7.org/linux/man-pages/man2/setns.2.html)가 mount 진입에 CHROOT와 ADMIN을
함께 요구함을 확인했다. 이 누락이 재현 가능한 설정 결함이며 EPERM만으로 다른 원인을 모두 배제하지는 않는다.
제품은 capability mask 및 사전 namespace probe를 추가했다. 첫 원문/부분 출력은 그대로 남긴다.

수정된 별도 새 Pod `61bf8d18-3040-4605-abb0-9d60c1feba0a`는 승인된 세 capability를 모두 사용했다.
첫 이름을 재사용/채택하지 않고 새 `runtime-link-pins-v0412`에 독립 intent로 설치했다.
mount-ID4635, bpffs device3145844/root inode1/root sticky0700,
private inode170930924/root0700을 같은 original receipt와 대조했다.
두 Pod/ConfigMap은 기록된 UID precondition으로만 삭제했다. 설치 Pod 소실 뒤 기존 읽기 helper에서
같은 host namespace/boot·mount ID·filesystem magic·root/private inode를 대조했다.
이는 **실제 설치 actor/Pod 수명보다 긴 mount 수용**이다. host reboot/전원 장애·GPU link/pin·runtime
owner crash 수용은 아니다. bpffs는 boot 간 영속 디스크 저장소가 아니며 boot 변경 시 이 receipt를 재사용하지 않는다.

## 기존 운영 builder 입력

trusted host 운영자는 원래 receipt를 독립 SHA로 확인한 뒤 기존 builder의 선언 입력을 사용한다.
발견/현재 경로 recapture로 원래 receipt를 대체하지 않는다.

```python
# trusted host setup; host is the EXISTING OriginalGPUHostInstaller,
# with its original independent custody/current central authority, NOT this receipt.
from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
from gpu_platform_agent.scoped_runc import DirectoryPin

runtime = OriginalGPUHostRuntime(
    host,
    link_pin_directory="/var/lib/gpu-platform/runtime-link-pins-v0412/original",
    link_pin_directory_pin=DirectoryPin(**original_receipt["private_directory_pin"]),
)
```

이 입력 연결은 기존 builder를 재사용하는 선언 방법이며 이번에 실제 GPU runtime을 시작했다는 뜻이 아니다.
실제 사용자 LWS/source 신원과 기존 S1/중앙 authority가 함께 수용돼야 GPU 실행과 정산을 진행한다.
actual 제품 image는 v350/기존 host capsule payload9b8e9c8/native pair365로 이번 wheel과 다르다.

## 검증과 다음 필수 작업

고정 source1,284·관련10파일 source301/301(112.188초), 새 설치본 같은301/301(112.150초)·신규44 양쪽 통과다.
실패/오류/skip0·사례 일치·원래 네 Popen씩 terminal/JUnit을 보존했다. 첫301/297의4실패는 TEST root PID1
namespace 접근이며 TEST fixture만 보정했다. 제품 bytes는 실제 수정 설치본과 같다. 첫 예비30의20실패는
TEST 임시 경로 mode였고 예비 보정30/30·확장44/44와 모든 XML도 보존한다.
fresh offline7/31/27/624payload, 새 /tmp PG split roles/migrate→owner bootstrap→check·공식 API/CLI/worker
재시작6/dump restore를 수용했다. 주 interpreter 제품 module366는 새 prefix이고 TEST peer repo imports는 남는다.
전체436파일10,982는 수집만이며 전체 회귀 실행/통과0이다. Ruff/format1,115/mypy548,
보호63/11/45/native62/history 및 이전 private92 SHA 대조도 통과했다.
상세 원문/Popen/JUnit/보호 자료 SHA는 연결된 검증 JSON을 따른다. TEST mount/PID1/syscall fixture는 실제 kernel/GPU 권위가 아니다.
최신 source의 전체 회귀는 별도이며 과거/예비/설치본 통과 수를 서로 합산하지 않는다.

다음 P1-O3: Known pin 뒤 Program/Ready가 없는 초기 실패 제어를 기존 전체 Owned/S1에 연결하고,
실제 운영 builder/owner 소실·GPU 집행·전체 반환·적격 기존 중앙 비영 정산·멀티노드를 수용한다.
Spark는 전용 parent/capsule/mount가 아직 미설치다. 이어 같은 실제 P2 official offline API/CLI/worker
여정 → P3 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀다. 첫 배포판은 미완료다.
보존35DB·SQL001..062·uv.lock·원본11/동결45/native62/history, 과거 미확정 부채를 보존한다.
같은 승인 host 조합은 재요청하지 않는다. 선택 기능을 추가하지 않는다.
