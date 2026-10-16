# v0.666 — RM export/import와 마지막 복제 FD의 메모리 수명

기준 `ee0824b` / 개발 v0.666 / schema062. 제품 source7b63306/image657 유지.
[실제·LOCAL 증거](../evidence/rm-export-reference-lifetime-v0666-2026-10-16.json). **첫 배포판은 미완료**이며 실제 사용자 GPU/전체 반환/중앙 비영 정산 수용이 아니다.

## 구현 계약

새 `runtime_rm_export_references.OwnExportReferences`는 기존 자기16KiB CACHED/NO_MAP
메모리0x1003/device0x1001만 취급한다. NVIDIA580.178.04 공개
[ctrl0000unix.h](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/common/sdk/nvidia/inc/ctrl/ctrl0000/ctrl0000unix.h)의
Object16/Export24/Import20/Control32 ABI를 대조한다. kernel-level export0x3D05의 fd는
**미리 연 자기 nvidiactl FD 입력**이다. RMAPI library의 output FD/EMPTY_FD shortcut·legacy escape와 혼동하지 않는다.
import0x3D06은 같은 자기 FD와 이미 준비된 자기 목적 root만 쓴다. 기존 GET-only `_Session.get` 허용 목록은 넓히지 않았다.

source/destination 원래 session·공통 control FD/current callback·서로 다른 원래 root·PID/TID를 고정한다.
각 effect 앞뒤 현재성·Control/body 불변·성공 status를 대조하며 객체/경로/명령/flags 임의 입력은 없다.
export 뒤 `F_DUPFD_CLOEXEC` 한 번·원래 FD/복제본 CLOEXEC를 확인한다. import intent는 I/O 전에
소비해 응답 유실·권한 철회 뒤 재발행하지 않는다. 다른 FD를 채택/종료하지 않는다.

각 FD를 close **이전** 소비한다. close 예외는 재시도하지 않고 실패를 보존해 clean report를 막는다.
권한 철회나 binding drift 뒤에도 자신의 이미 열린 FD만 finally로 정리한다. 다른 PID/TID는 원래
FD를 인수/종료할 수 없다. 기존 root·GPU/control FD 단회 정리와 ExitStack을 재사용한다.
명시적 `export_references=True`는 기존 page+DMA 관측을 요구하고 기본4단계 출력은 그대로다.
추가2단계에도 오류0 검사를 적용한다. 실제 overlay 종료 뒤 그 검사를 한 줄 보강했으므로 아래
실제 시험 SHA를 최종 소스 SHA로 바꿔 표시하지 않는다(증거의 exact diff/두 SHA 참조).

generator와 기존 **32 bytecode SHA**는 불변이다. 새 source/key/회계기/host-heap-zero gate·
S1/actor/ALL/physical issuer·usage/release/원장/Credit/SQL/제품 배포 변경0이다.

## 실제 두 순차 시험

기존 승인 helper/node/boot/현재 권한·Ready4/원래 DB UID·RO host root·고정 module SHA/build-id/
srcversion·kernel7.0.0-1019-nvidia/driver580.178.04/normal ftrace6을 확인했다.
각각 자기 root2/16KiB request/일반 GPU-control FD와 export 원본1+복제본1·기존 trace60FD/
normal16hook을 사용·정리했다. 외부 FD 전송/recipient·Linux DMA-BUF·GPU VA/channel/mmap/
계산/reset·새 host파일/Pod/RBAC/mount/OS/제품/DB 변경0이다. reviewed in-memory overlay이며
설치된 ARM 제품이나 공식 사용자 grant 수용과 다르다.

| 두 변형 각각의 관측 단계 | 같은 page pending | 같은 DMA pending | 양성 free/unmap |
| --- | --- | --- | --- |
| export/import·dup 완료 | 1 | 1 | 0/0 |
| source root 종료 | 1 | 1 | 0/0 |
| destination root 종료 | 1 | 1 | 0/0 |
| 일반 GPU/control FD 종료 | 1 | 1 | 0/0 |
| export 원본 FD 종료 | 1 | 1 | 0/0 |
| 마지막 export 복제 FD 종료 | 0 | 0 | 1/1 |

각 단계 exact backing link1·unlinked0·오류0·16hook kernel/BPF miss0이다.
root 종료나 일반 FD 부재가 아니라 **살아 있는 export 참조와 마지막 동일 객체의 양성 해제**를
대조했다. 실제 physical bytes/page 수·정밀 이벤트 선후·모든 target 자원을 입증한 것은 아니다.
원래 OS final은 비연속81/80/pending1, 연속80/79/pending1·Incomplete 그대로다.
일반 FD 종료 직후 원문도 별도 보존했고 cache 추정 제외/원문0 덮어쓰기0다.

## 명확히 남는 경계

이것은 **일반 RM export/import FD이지 Linux DMA-BUF가 아니다.**
[nv-dma.c](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv-dma.c)의
imported exporter-owned mapping·peer/hardware drain/외부 recipient까지 책임을 검증했다고 주장하지 않는다.
새 자기 backing 두 개의 이력이며 preexisting/pool/deferred/firmware·완전 target graph는 남는다.
현재 원래 S1/end/fence/완전 host FD-VMA·적격 반환 source와 실제 user GPU/중앙 정산 연결도 미완료다.
서명/ACK/Pod 종료/timeout/관측 누락·합성 fixture로 이를 대체하지 않는다.

## 최종 관련 시험·운영 보존

관련28파일 **1636 수집/1636 실행/1636 통과·신규98**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1651 전후SHA 일치/기존1647 불변·전체0다.
ABI/잘못된 FD·object·EMPTY_FD·현재 권한·session drift·응답 유실·단회 import/재시작 거절·
부분 open/export/dup/import/close·fork/thread 소유권·23개 whole-probe fault×두 변형·추가 관측
오류 거절·원래 S1/actor/physical/ALL을 검증했다. positive kernel port는 TEST이며 위 actual과 합산하지 않는다.
예비303 통과 및 오류 기대값 수정 전173 통과/4 실패·첫8shard 실행은 최종과 별도 보존한다.
현재 최종 소스의 fresh collection/JUnit ID 합집합과 SHA를 대조했고 로컬 DB는 새 /tmp만 사용했다.

후속 공식 사용자 TLS GET·제품4 Ready/restart0/runtime15 import SHA·원래 Secret non-release/PVC/
DB UID/node boot/helper·Unknown180µC/Credit 차단/예약 active·source0/report 없음/release false를
확인했다. 보존35DB·운영 SQL 접촉0·SQL001..062/uv.lock/원본11/동결/역사적 서명/민감 dump와
oldGap을 보존했다. 전체 프로젝트 회귀는 RC source 고정 뒤이며 이번 전체 수집/실행0다.

## 다음 개발·시험

다음 **P1-O3/R2:** 실제 Linux DMA-BUF/exporter-peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 확인해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM export 실험을 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.
