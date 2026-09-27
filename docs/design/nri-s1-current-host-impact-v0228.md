# v0.228 current NRI socket·journal host 영향 preflight

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-current-host-impact-v0228-2026-09-28.json),
[v0.227 current image import](nri-s1-current-image-import-v0227.md),
[v0.226 synchronized lease](nri-s1-synchronized-socket-session-v0226.md)을 함께 본다.

## 목적과 경계

actual socket lease 전에 현재 host object와 새 source directory 영향을 구체화한다. 새
`probe_nri_s1_host_impact.py`는 owner-private kubeconfig/target과 expected subject를 받아 current target을 앞뒤 두
라운드 확인하고, 현재 subject의 `gpu-operator` Pod exec 권한과 pinned NVIDIA toolkit helper UID/imageID/Ready/
read-only `/host` mount를 확인한다. helper에서 실행하는 host 명령은 아래 세 경로의 exact `/usr/bin/stat`뿐이다.

- `/run/nri/nri.sock`
- `/run/nri`
- `/var/lib/gpu-platform/boundary-observer`

probe는 connect, mkdir, chown, chmod, source/key 생성, Kubernetes object create/delete를 하지 않는다. 결과는 새
mode0700 parent의 mode0600 O_EXCL/fsync canonical receipt로 쓰고 offline strict verifier가 target과 다시 묶는다.
404·Pod 종료·관측 누락을 반환이나 권한으로 쓰지 않으며 allocation/fence/release·회계 필드는 모두 false다.

## 현재 actual 결과

current subject는 `user-25cp2`이고 cluster·두 pilot namespace·`workstation1` UID, boot
`b75565e4-29cf-4559-a17b-90371d0f177d`, containerd2.2.3-k3s1이 v0.227과 같았다. helper UID
`96d9acc1-4813-4108-8875-46c7c01d40a1`과 imageID `c927adbc…029c`도 앞뒤 current였다.

actual host snapshot은 다음과 같다.

| 경로 | device/inode | owner | mode | 종류 |
| --- | --- | --- | --- | --- |
| `/run/nri/nri.sock` | `26/2076240` | `0:0` | `0755` | socket |
| `/run/nri` | `26/2354` | `0:0` | `0700` | directory |
| `/var/lib/gpu-platform/boundary-observer` | `64512/1851364` | `0:0` | `0755` | directory |

따라서 다음 mutation의 정확한 최대 범위는 새 source 자식 하나를 UID/GID10001 mode0700으로 만들고, socket의 같은
device/inode에만 `root:10001 0770` lease를 적용한 뒤 v0.226 ready 결정 직후 `root:root 0755`로 원복하는 것이다.
필요 host capability는 `CHOWN`, `DAC_OVERRIDE`, `FOWNER`로 고정한다. `/run/nri` parent chmod, `/host` 전체 RW mount,
containerd restart, 기존 journal child 변경, image GC는 계획에 포함하지 않는다. 실제 session manifest는 새 source ID를
먼저 고정하고 exact child `DirectoryOrCreate` mount와 exact socket `Socket` mount만 사용해야 한다.

이 preflight는 해당 mutation을 승인하거나 수행하지 않는다. v0.227의 명시 승인 범위는 import/CPU smoke까지였으므로
새 source child 생성과 socket lease는 후속 exact manifest/server dry-run/UID cleanup 계획을 검토한 뒤 별도 실행한다.

## 실패·경쟁·재시작 시험

집중 **14/14**, target/helper/stat/lease 관련 6파일 **107/107**, 전체 NRI+user LWS **690/690**이 socket 허용
환경에서 통과했다. subject/exec 거절, helper UID 교체, symlink/type·owner/mode drift, target boot drift, 기존 output,
public parent, receipt 변조/target 불일치, competing writer와 multiline/negative stat을 닫았다. 제한 sandbox의 같은
690건은 Unix socket bind/send EPERM 때문에 597통과·61실패·setup error32였고 제품 결과에서 제외했다.

현재 전체 **5,102건은 수집만** 했고 최신 전체 실행은 v0.224의 **5,070/5,070**이다. 실제 cluster object·host
permission·socket connection·GPU·managed DB·중앙 회계 변경은0이다.

## 다음 티켓

다음은 새 실제 user LWS graph가 살아 있는 동안 source ID를 먼저 고정하고 exact child만 만드는 host stage와,
current v0.227 image의 bounded one-shot session manifest/lifecycle을 구현한다. projected token은 UID10001 owner-only
파일로 제한 투영하고, root coordinator와 non-root observer를 분리하며, apply 후 observer 시작·ready 후 same-inode
원복·failure/restart·UID cleanup을 로컬/서버 dry-run으로 닫는다. 그 구체 manifest가 현재 영향 receipt와 일치한 뒤에만
actual lease를 실행하고 raw/head/ACK·Gap/replay를 기존 중앙 경로로 보낸다.
