# v0.669 — 다른 자기 프로세스의 DMA-BUF 참조와 양성 반환

기준 `62a0d28` / 개발 v0.669 / schema062. 제품 source7b63306/image657 유지.
[실제·LOCAL 증거](../evidence/linux-dmabuf-child-reference-v0669-2026-10-16.json). 첫 팀 배포판·실제 사용자 GPU·중앙 비영 정산은 미완료다.

## 해결한 경계와 계약

기존 같은 process/root·FD import 순서만으로 다른 process가 유지하는 참조를 설명할 수 없었다.
기존 `OwnDMABufReferences`의 verified 원래 FD/inode/size/exporter와 현재 owner/session을
재사용한다. 새 `OwnDMABufRecipient`는 그 FD 하나만 새 private Unix SOCK_SEQPACKET
socketpair의 SCM_RIGHTS로 자기 원래 child에 전달한다. Popen과 즉시 연 원래 pidfd를 보존하고
child의 ready/held PID와 metadata를 대조한다. 임의 recipient/PID/FD/path/command·tenant 입력0이다.

child는 `close_fds=True`/단일 socket pass_fds/isolated Python이며 RM/control/GPU/BPF trace FD를
상속하지 않는다. LD/Python 주입 환경을 제거하고 boot·동일 non-root cgroup/device/inode·root uid를
확인한다. `MSG_CMSG_CLOEXEC`로 원래 FD를 받고 크기16384·exporter nv_dmabuf·inode를 대조한다.
부모 기존 원본/복제 FD와 child 수신 FD는 번호가 아니라 같은 underlying identity로 연결한다.
child는 import/VA/mmap/계산 없이 FD만 유지한다. 기존 owner-bound reference를 child가 채택하거나
PID/TID를 수정하지 않는다. 기존 source/key/S1·usage/release·원장·Credit·SQL·ALL gate 변경0이다.

전송 전에 started/sent를 소비하며 ACK 유실/잘못된 PID/metadata/관측 timeout에서는 재전송·재기동·
새 FD 탐색을 하지 않는다. 매 I/O 경계 전후의 원래 owner/current/session/group binding을 검사한다.
정상 X 명령 또는 원래 Popen SIGKILL 뒤 wait 결과와 같은 pidfd의 POLLIN만 barrier로 받는다.
barrier는 프로세스 종료이며 물리 반환 fact가 아니다. 원래 page/DMA map이 별도로 같은 객체의
양성 파괴 복귀와 exact backing link를 증명한다. pointer/실제 FD 번호/child PID를 보고하지 않는다.

실패/현재 권한 상실 시에도 자기 known child만 terminate→bounded wait→필요하면 kill/wait로
정리하고 socket/pidfd를 consume-before-close한다. 부분 전송/관측/정리 실패에는 clean report가
없다. cleanup timeout을 terminal/반환으로 표시하지 않는다. 원래 page/DMA capture는 child보다
먼저 시작하고 종료 뒤 대조까지 유지한다. 새 hook/profile/kernel module을 더하지 않았다.

## 실제 승인 범위·환경·결과

기존 승인 helper의 hostPID/RO host root·node/boot/namespace/helper UID·현재 exec 권한·제품 Ready4·
원래 DB UID를 전후 확인했다. kernel7.0.0-1019-nvidia/driver580.178.04/module SHA/build-id/srcversion과
normal ftrace6을 RO preflight로 대조했다. 이전 OS 업그레이드나 제품657 공급을 반복하지 않았다.
이전 자기 child 승인에 대해 변경분은 같은 helper/cgroup 내 private socketpair·원래 child1·
자기 DMA-BUF FD1 전달뿐이다. 외부/tenant 수신자·새 host 파일/Pod/RBAC/mount/OS/제품/DB 변경0이다.

두 실제 실행은 각각 자기16KiB 비연속 메모리·root2·정상 RM duplicate1·export원본/복제 FD2이며
기존16 hook/60 transient trace FD를 사용했다. legacy private 디렉터리 `noncontiguous`는 정상,
`contiguous`는 SIGKILL 선택자다. **두 실행 모두 비연속**이며 physicality 변형으로 보고하지 않는다.
SIGKILL intent의 legacy `contiguous=true`도 순서 선택자의 잔재다. 원문을 수정하지 않았으며,
메모리 물리성은 고정 실행 코드와 결과 ABI flags0x40001010으로 대조한다. 해당 bool을 물리성 증거로 쓰지 않는다.

| 원래 관측 단계(정상·SIGKILL 동일) | page/DMA pending | 같은 page free / DMA unmap |
| --- | --- | --- |
| source root 종료·destination root 종료 | 1 / 1 | 0 / 0 |
| 부모 일반 GPU/control FD 종료 | 1 / 1 | 0 / 0 |
| 원본·마지막 복제 export FD 종료 | 1 / 1 | 0 / 0 |
| 원래 child exit/pidfd 뒤 원래 map 대조 | 0 / 0 | 1 / 1 |

각 일곱 snapshot의 page1/DMA1 exact link1·unlinked0을 보존했다. 마지막에만 같은 backing의 양성
page free/unmap link1이며 오류0·16 hook kernel/BPF missed0이다. 각 trace60FD/export2FD와 child
수신 FD/두 socket 끝/pidfd를 정리했다. 두 actual intent의15 module SHA는 최종 소스와 일치한다.
원래 OS89/88/pending1·Incomplete는 그대로다. heap/cache 임의 제외·all-host-heap-zero 새 gate0이다.

이 결과는 외부 process의 FD-holder가 마지막 backing 참조가 될 수 있음을 직접 확인한 것이다.
child의 새 RM import·다른 GPU peer·원래 exporter process 상실·preexisting/pool/deferred·전체
user target graph/firmware drain을 검증한 것은 아니다. observer owner 상실 시험도 아니다.
현존 original S1/end/fence/완전 host FD-VMA·실제 공식 GPU/raw/archive/headACK와 중앙 현재 심사는
별도로 남는다. component pending0을 전체 반환/source/정산 권위로 올리지 않는다.

## 최종 시험·보존

관련32파일 **1988 수집/1988 실행/1988 통과·신규100**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1659 전후SHA 일치/기존1655 불변·전체0다.
신규100은 원래 process/socket TEST 포트의 전송/ACK 유실·철회·binding 경쟁·다른 PID/TID·
동일 pidfd barrier·부분/반복 정리·timeout·두 whole-probe 정상/실패와 실제 CPU memfd 전송2를
포함한다. CPU memfd child 시험은 root/exporter metadata에 명시적 TEST 치환을 사용하며 실제
DMA-BUF 증거가 아니다. 최초 sandbox socket EPERM으로251 통과/2실패 후 호스트 문맥 예비253
통과를 확인했다. 이 수는 최종에 합산하지 않는다. 관측 bytecode36개 SHA는 이전과 동일하다.

문서/OpenAPI/CRI proto/Ruff/check-format/diff/protected baseline7 검증을 수행한다. 새 /tmp PG만
허용하며 이번 운영 DB SQL·35DB 접촉0이다. SQL001..062/uv.lock/원본11/동결/역사적 서명/민감 dump/
oldGap을 보존했다. 사후 공식 사용자 TLS GET·Ready4/restart0/runtime15 SHA·원래 Secret 비release/
PVC/DB UID·node boot/helper와 Unknown180µC/Credit 차단/예약active·source0/report없음/releasefalse를
확인했다. source 고정 후 RC 전체 회귀는 남으며 이번 전체 수집/실행0이다.

## 다음 필수 개발·시험

다음 **P1-O3/R2:** 외부 process importer·원래 exporter 상실과 target preexisting/pool/deferred 참조 완전성·원래 observer owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 단순 child FD-holder 반복·oldGap/Unknown 소급 해제0다.
