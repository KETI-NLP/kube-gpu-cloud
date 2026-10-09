# v0.498 — 단일 kubelet drop-in 내구 발행·원래 파일 철회

기준 `e6892b8` / v0.497 / schema062다. 완료된 GET-only 신원/실제 named worker lifetime은 반복하지 않는다.
[실제 경로 진단](runtime-live-route-preflight-v0497.md)을 바탕으로 독립적인 로컬 구현을 완료한다.
[구현](../../packages/agent/src/gpu_platform_agent/runtime_kubelet_route.py),
[시험](../../tests/test_runtime_kubelet_route.py),
[검증](../evidence/runtime-kubelet-route-v0498-2026-10-09.json).
이번은 파일 custody 구현/로컬 시험이며 실제 kubelet 재구성·GPU 수용이 아니다.

## 계약과 구현

installer-only `python -m gpu_platform_agent.runtime_kubelet_route`의
`prepare → publish → verify/retire`를 추가했다. CLI는 실제 UID/GID0과 고정 host 대상만 허용한다.
core의 임시 디렉터리 시험은 호출자 소유 Linux 파일 시험이며 root/클러스터 권한 증거가 아니다.

- 고정 대상은 `/var/lib/rancher/rke2/agent/etc/kubelet.conf.d/99-gpu-platform-pilot.conf` 하나다.
  원래 `00-rke2-defaults.conf`, containerd/NVIDIA/main/import 설정은 수정하지 않는다.
  body는 KubeletConfiguration v1beta1의 endpoint 하나만 담은 완전한 JSON/YAML-subset다.
  endpoint는 기존 platform-parent 아래 Unix 경로로 제한한다. listener 생성/접속/현재성 보증은 없다.
- prepare는 외부에서 독립적으로 확보한 원래 parent/defaults dev/inode/owner/mode/hash와 현재 kernel boot를 대조한다.
  원래 node/cluster/boot UUID를 닫힌 plan에 기록하지만 Kubernetes 현재 권한을 대신 검사하거나 부여하지 않는다.
  nofollow ancestor walk/기존 DirectoryPin·strict JSON/canonical digest를 재사용한다.
  같은 filesystem의 새 private0700 operation 안에 body600·plan600을 O_EXCL/fsync로 준비한다.
  준비 유실 시 새 plan으로 대체하지 않고 원래 디렉터리의 verify/원래 plan 재개로 확인한다.
- publish는 원래 host parent에 cooperative flock을 걸고 경로/pin/defaults/boot를 재검사한다.
  내구 publish intent 후 이미 열린 body FD의 정확 inode를 no-replace hardlink로 최초 노출한다.
  완전한 body만 `.conf`로 보인다. 파일/parent fsync와 불변 receipt를 기록한다.
  응답 유실 후 원래 inode/body와 같은 intent가 있으면 재개하되 재발행하지 않는다.
  intent 뒤 original이 없으면 효과 불확실로 거절하며 자동 재생성하지 않는다.
  다른 inode가 같은 bytes를 가지더라도 인수하지 않는다. intent/receipt도 plan에 정확히 결속해 검사한다.
- retire는 새로운 실행 조건과 분리한다. defaults 변경·boot 교체·daemon/DB 장애를 정리의 새 prerequisite로 만들지 않는다.
  원래 parent/private operation·stage와 원래 발행 intent는 여전히 확인한다.
  원래 leaf의 dev/inode/mode/owner/body를 검사하고 Linux renameat2(RENAME_NOREPLACE)로
  원래 private directory의 `retained`에 옮긴다. 어느 bytes도 unlink/overwrite하지 않는다.
  rename 응답 유실·프로세스 종료는 원래 retained inode/leaf 부재로 재개한다.
  철회 후 publish 거절·준비만 한 plan의 철회는 host 파일 변경 없이 stage를 보존한다.
- verify는 불변 과거 plan/body/intent/receipt만 읽는다. host가 사라져도 과거 기록을 검사할 수 있다.
  현재 route/노드 권한/재기동/GPU/정산을 검증했다고 반환하지 않는다.

`flock`은 공식 cooperating writer의 경쟁을 직렬화한다. Linux rename은 inode 조건부 삭제 CAS가 아니다.
비협조 privileged writer가 사전 검사와 rename 사이에 leaf를 바꾸면 이동 후 원래 inode 검사가 거절한다.
unknown 파일은 no-replace로 되돌리며, 이미 새 leaf가 있으면 두 bytes를 모두 보존하고 성공 receipt를 쓰지 않는다.
이 보상/보존 경로를 외부 privileged writer까지 포함한 원자 conditional-delete로 과장하지 않는다.
파일 철회는 운영상 kubelet 원복/Ready 회복이 아니며 이후 실제 설정 reload·configz·비소유 workload 검증이 별도로 필요하다.

## 실패·경쟁·재시작 검증

실제 임시 파일의 inode/hardlink/rename/fsync, 32개 cooperating 경쟁, 서로 다른 plan 경쟁,
foreign 동일 bytes inode/교체 경쟁, symlink/ancestor/operation 교체, 원문/pin/receipt 변조,
link/rename/fsync 응답 유실, 실제 child os._exit 직후 원래 plan 재개를 시험한다.
부트/defaults 변화는 새 publish를 거절하되 정확 원래 파일 정리를 막지 않는다.
read-induced atime은 내용 변경이 아니므로 제외하고 mtime/ctime/size/nlink/원래 identity 검사는 유지한다.
기존 original kernel/FD·startup/whole-command/frontend/envelope/scoped-runc 계약도 관련 회귀로 검사한다.
기존 host/lifecycle ports는 TEST이며 native 파일/FD 실행 시험도 실제 allocation/fence 권위가 아니다.

관련7파일 **210 수집/실행/통과**·신규41·JUnit90.628초·fail/error/skip0·경고2다.
전체524파일 **14,300 수집만/전수 실행0**이다. JUnit/source SHA는 연결된 증거에 기록한다.
최초 parser label 누락과 후속 atime 오판/제한 sandbox 원래 프로세스 검사 오류는 최종 통과와 분리한다.
후속 실패 로그/JUnit을 private 보존한다. 첫 25개 terminal 시험의 전체 로그는 보존되지 않아 그렇게 표시한다.

## 적용 경계와 다음 필수 티켓

실제 클러스터·DB·host 쓰기/권한/Pod 변경은 이번에 0이다. 설치된 v490 capsule과 제품 image455는 갱신하지 않았다.
신규 agent module/test2를 추가했으므로 기존 installed source manifest와 최신 개발 소스를 동일하다고 표시하지 않는다.
원래 source1437/native70·SQL001..062/uv.lock63·원본11/frozen45/역사적 서명/직전 private45 SHA는 보존한다.
기존 중앙 usage/release·원장·Credit/Unknown/예약/slot 경로는 변경하지 않았고 새로운 회계기/실행 권위를 만들지 않았다.
이 private plan/intent/receipt는 파일 custody 기록일 뿐 source/S1/중앙 심사 journal의 대체가 아니다.

다음 P1-O3은 이 CLI의 공식 공급물/원래 source binding 연결과 실행 operator의
전환/실패 원복 절차 통합이다. 이미 완료된 identity/named worker/과거 source CAS 시험은 반복하지 않는다.
실제 적용 전 현재 owner/node/원래 UID/boot/config pin/공유 workload 영향과 기존 승인을 다시 대조한다.
새 writable kubelet.conf.d·추가 SETPCAP/NET_ADMIN/NET_RAW·한 노드 kubelet 재기동의 명시 범위는 아직 실제 적용하지 않았다.
기존 승인된 SYS/RO root/platform-parent/RBAC 범위는 반복 승인 요청하지 않는다.

한 노드 전환 뒤 fresh original kubelet/connected primary hold→동일 creator의 기존 v4 최초 whole listener 순서를 연결한다.
진단 PID/옛 pidfd/listener를 자동 인수/rebind하지 않으며 whole RKE2/containerd 재시작을 추론하지 않는다.
원래 containerd/NVIDIA/defaults/DB/PVC/기존 pilot을 보존하고 공백·비소유 pass-through·실패 원복을 실제 시험한다.
이후 RuntimeClass/native full packet·양 arch CNI/NP→GPU/독립 raw/archive/headACK/재전송/current/철회·물리 반환→
같은 사용자 LWS 비영 기존 정산/Credit/claim·멀티노드→같은 설치 P2/P3/RC·최종 고정 전체 회귀다.
첫 배포판은 아직 미완료이며 fixture/leaf 부재를 GPU/fence/Unknown 해제 근거로 쓰지 않는다.
