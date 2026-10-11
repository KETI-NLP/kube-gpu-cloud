# v0.539 — read-only 이미지 검증과 양 노드 사용자 원문 공급

기준 `85dad0ad4192d23833804f3e9ba2f5a1cac07530` / v0.538 / schema062.
[현재 상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[실제·로컬 증거](../evidence/runtime-readonly-image-inputs-v0539-2026-10-11.json).
P1-O3의 독립 실행 입력 준비이며 first whole/Owned·GPU·반환·비영 정산 수용은 아니다.

## 실제 결함과 구현

원래 RO helper에서 설치된 pause archive의 검증이 실패했다. 원래 verifier의 예외 분류는
`tempfile.TemporaryFile`이 `/tmp`, `/var/tmp`, 현재 root의 EROFS와 `/usr/tmp` 부재 때문에
임시 경로를 찾지 못했음을 확인했다. archive 누락이나 노드 종료로 해석하지 않는다.
기존 manager의 자식 환경도 `LANG=C`, `GOMAXPROCS=2`만 전달하므로 개발 호스트의 TMPDIR 설정은
이 host 실행 결함을 해결하지 못한다. 새 scratch mount/권한/설정 조건을 추가하지 않았다.

기존 `gpu_platform_agent.runtime_image._archive_tree`의 임시 디스크 의존성을 제거했다.
원래 retained archive FD의 seekable blob에서 모든 decoded bytes의 diffID·전체 누적 크기를 확인하고,
같은 decoded stream을 되감아 기존 tree 규칙으로 읽는다. gzip CRC/length footer와 tar 뒤의 bytes도
첫 전체 읽기에 포함한다. 원래 FD의 inode/owner/mode/nlink/size/mtime/ctime을 재읽기 전후에 대조한다.
`BoundedReads.seekable()`은 실제 source의 능력을 전달한다. 무조건 True나 stream-mode tar로 바꾸지 않는다.
extension header의 사전 read 상한·compressed digest·manifest/config/arch·whiteout/hardlink/symlink/xattr·
기존 크기/entry 제한을 유지한다. 추가 decode 비용이 있지만 expanded layer를 임시 디스크에 쓰지 않는다.
새 image profile/API/journal·권위·중복 회계기는 없다. 기존 SandboxImageApproval/ImageRootfs 경로가 재사용한다.

## 실제 공급과 현재 배포의 차이

처음 조회한 primary `k8s.io` cache에는 Python image 이름이 없었다. 이를 content blob의 전역 부재나
GPU 실행 불능으로 확대하지 않았다. pull/export/import 대신 v0.507에서 보존한 동일 승인 OCI 원문을 재사용했다.
AMD64 47,575,040bytes와 ARM64 47,185,920bytes의 SHA와 manifest/config/tree는 당시 자료와 동일하다.
기존 pause 원문은 재공급하지 않았다.

실제 workstation1/amd64와 spark-6bd6/arm64의 기존 prefix
`/var/lib/gpu-platform/runtime-pilot-cdb7d5ee61934db68708d5eb723487de/images/`에
각 `approved-user-amd64.tar`, `approved-user-arm64.tar` 한 파일을 처음 공급했다.
기존 3-cap(SYS_CHROOT/SYS_PTRACE/SYS_ADMIN)·hostPID·Unconfined·RO host root·RW exact platform parent
승인과 효과를 대조했다. privileged/hostNetwork=false·NNP·RuntimeDefault·SA token0·bounded CPU/memory이며
system namespace의 임시 CPU Pod2와 해당 label deny-all NetworkPolicy2만 생성했다. 새로운 host observer/RBAC는 없다.
일반 Kubernetes가 관리하는 임시 Pod의 기존 CNI 수명과 독립 runtime의 CNI ADD/DEL 시험은 구분한다.

TLS kubectl exec로 보존 원문을 전달하고 원래 directory FD에 O_EXCL/NOFOLLOW0600·fsync했다.
부분 출력/관측 유실은 보존하며 덮어쓰기·재시도/채택하지 않는다. 두 노드 모두 full OCI 검증을 통과했고,
원래 UID 조건부 정리 뒤 **독립 RO helper**에서 같은 archive inode/SHA·manifest/config/tree를 다시 확인했다.
기존 manifest 파일46·directory29·AMD source 원문231·pause, source4/revision8의 공식 TLS current GET·CNI6 pin/SHA·
원본 CNI/자격·나머지 빈 layout을 보존했다. 과거 모든 host capsule의 새 full 재감사를 주장하지 않는다.

검증은 SHA 고정한 **현재 제품 verifier를 operator-side 메모리에서 실행**한 것이다.
image523/host package536/payload697/source8은 유지했다. 새 verifier539의 coherent host 설치와 native 수용은 아직 없다.
공식 CLI 전후 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node UID/boot/helper·Draft1/placement1/
Ready scope5/policy2/Credit 유지다. 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.
같은 fixture issuer/key/subject의 1시간 읽기 token2만 새로 준비했고 제품/Rancher/CNI 자격 회전은 없다.
host write는 실제다. 새 user group/예약/GPU·S1/daemon/first whole·kubelet 신호/device BPF·source CAS·
수동 DB/보존35DB/old pilot DB 접촉은 없다.

## 시험·실패 기록

신규19는 amd64/arm64·single/multi index·gzip/plain에서 tempfile/gettempdir 실패에도 같은 검증,
재읽기 중 원래 archive drift, 전체 padding/trailing diffID·다중 layer 크기 상한·gzip CRC/length footer,
실제 seek 능력 위임·read 상한, 32 독립 reader와 새 격리 프로세스 재시작을 시험한다.
기존 image/native/release/sandbox/member/host execution/startup 관련12파일
**435 수집/실행/통과**·fail/error/skip0·경고2·555.32초다. 최종 source와 관련 collection/JUnit case가 exact다.
전체556파일 **15,534 수집만/전수 실행0**이며 전체 통과가 아니다. 새 `/tmp` PostgreSQL은 종료·자체 잔존0이다.

초기 집중42fail/38pass/22error는 seekable 미위임을 드러냈다. 보정 뒤105pass/1fail은 원래 kernel peer 검사 거절이며
최종 host process view의 회귀는 모두 통과했다. 앞의 수는 최종 성공에 합산하지 않는다.
실제 읽기 실패6(원래 scratch·보강 전 rewind·두 cache 이름 조회·두 empty-array dry-run 차이)을 보존했다.
dry-run의 빈 ingress/egress 배열 생략은 동일 deny-all 의미로 작성기를 보정했고 최초 자원 생성 전 실패였다.
옛 전수 collection의 랜덤 UUID/certificate 표기15 차이는 함수별 수로 대조하고 이번 관련 JUnit exact 조건은 유지했다.
source1487 중 agent/test2만 변경·다른1485/native70·SQL/lock63·원본11/frozen45·서명 이력·직전 private957을 보존했다.

## 다음 필수 개발·시험

이번 사용자/pause/CNI 원문을 재전송하지 않고, 결함 보정한 verifier를 나머지 독립 opaque/native 정적 입력과
기존 공식 coherent offline 조합/source current 연결에 포함한다. 실제 group/Pod selector·retained original manager FD와
조건부 원복을 연결해 checked first whole/Owned를 수행한다. 정적 준비 없는 Unknown·일회성 SELF probe는 하지 않는다.
효과 직전 현재 source/scope/권한/UID/boot/primary feature·Canal credential/IPAM/log/cache/route/NP 영향을 재검사한다.
이어 ARM CNI·실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드,
동일 설치의 P2 공식 사용자/복구·P3 운영/RC/최종 전수 실행이 남는다. 첫 배포판은 미완료다.
같은 승인 범위는 재질의하지 않는다. API404/Pod 부재/fixture/ACK를 native·반환·회계 권위로 해석하거나
Unknown 예약/Credit/slot을 강제 해제하지 않는다. 필수 종료 조건을 축소하거나 선택 기능을 추가하지 않는다.
