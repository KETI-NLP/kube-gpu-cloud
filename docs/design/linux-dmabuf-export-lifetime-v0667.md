# v0.667 — Linux DMA-BUF exporter와 마지막 복제 FD 수명

기준 `2361ac5` / 개발 v0.667 / schema062. 제품 source7b63306/image657 유지.
[실제·LOCAL 증거](../evidence/linux-dmabuf-export-lifetime-v0667-2026-10-16.json). 첫 팀 배포판·실제 사용자 GPU/전체 반환/중앙 비영 정산은 미완료다.

## 전용 ABI와 재사용한 구현

NVIDIA580.178.04 공개 [nv-ioctl.h](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/common/inc/nv-ioctl.h)와
[nv.c](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv.c)의
실제 GPU FD ioctl217(200+17)·2608bytes·status offset2600을 사용한다. RMAPI ctrl20803a01 또는
앞서 구현한 일반 RM export0x3D05의 입력 FD ABI를 raw kernel 인터페이스로 잘못 사용하지 않는다.
새 `runtime_rm_dmabuf_references.OwnDMABufReferences`는 자기16KiB memory0x1003 하나만
export한다. default mapping·mmap=false·offset0·count1·미사용 slot0을 고정하고 OS page-size
정렬을 검사한다. 임의 handles/flags/size·reuse·외부 FD 인수·peer attachment·GPU VA/연산0이다.

기존 RM export 소유권/duplicate/정리를 `_OwnReferenceFDs`로 추출해 두 경로가 공유한다.
원래 session/current/control-GPU FD/root/PID/TID·단회 시작·CLOEXEC·consume-before-close·
close 오류 이력·철회 뒤 자기 FD finally 정리는 유지한다. GET-only `_Session.get`·기본 probe
출력·기존32 bytecode·S1/actor/ALL/physical issuer·중앙 usage/release/원장/Credit/SQL 변경0이다.

명시적 `dmabuf_references=True`는 기존 page+DMA 관측을 요구하고 일반 RM export 모드와
배타적이다. 메모리는 기존 정상 RM duplicate로 자기 목적 root에도 공유한다. 마지막2개 FD
정리 단계와 관측/오류 검사를 기존 probe에서 재사용하고 결과는 별도 `DMA_BUF_references`다.

## FD 신원·실패 경계

ioctl 전에 ambiguous-output을 기록한다. 성공 result/status·원래 body(출력 fd/status만 제외)
불변·알려진 control/GPU FD와 다름을 확인한 경우만 반환 FD를 보유한다. copyout/응답 유실·
변조/실패/외부 FD는 탐색·재채택·재시도하지 않는다. 그런 실패에서 알 수 없는 자기 FD가
프로세스 종료까지 남을 수 있으므로 **clean report/물리 fact를 내지 않는다.** 이를 복구했다고
주장하거나 전체 host FD census로 추측해 닫지 않는다. 양성 kernel fault 시험은 하지 않았고
모호한 syscall/FD port는 LOCAL TEST로만 검증했다.

성공한 자신의 FD만 `/proc/self/fdinfo/FD`에서 최대4096bytes 읽어 fstat size·inode와
`nv_dmabuf` exporter·CLOEXEC를 검사한다. 원래 `F_DUPFD_CLOEXEC` 출력도 같은 device/inode/
size여야 한다. Linux의 공개 [DMA-BUF 구현](https://github.com/torvalds/linux/blob/v7.0/drivers/dma-buf/dma-buf.c)이
제공하는 메타데이터를 쓰며 내부 구조·참조수를 읽거나 count/FD 부재를 반환 권위로 쓰지 않는다.
inode/FD/주소를 공개 결과에 출력하지 않는다. metadata·마지막 현재성까지 성공한 뒤에만
verified latch를 세운다. 개발 중 duplicate identity 불일치 뒤 report가 성공할 수 있던 결함을
이 latch로 보완했고, 마지막 권한 철회도 같은 거절을 시험했다.

## 실제 두 순차 결과와 영향

기존 helper/node/boot/현재 권한·Ready4/원래 DB UID·RO host root·고정 kernel7.0.0-1019-nvidia/
driver580.178.04/module SHA/build-id/srcversion·normal ftrace6·OS page4096을 확인했다.
RO preflight는 마지막 latch 수정 전이며 FD 효과0의 호환 확인이지 최종 코드의 실행 수용이
아니다. 아래 두 실제 실행은 최종 module SHA와 모두 일치한다.

| 각 메모리 변형의 단계 | 같은 page pending | 같은 DMA pending | 양성 free/unmap |
| --- | --- | --- | --- |
| export·FD duplicate·자기 RM 공유 완료 | 1 | 1 | 0/0 |
| source root 종료 | 1 | 1 | 0/0 |
| destination root 종료 | 1 | 1 | 0/0 |
| 일반 GPU/control FD 종료 | 1 | 1 | 0/0 |
| DMA-BUF 원본 FD 종료 | 1 | 1 | 0/0 |
| 마지막 DMA-BUF 복제 FD 종료 | 0 | 0 | 1/1 |

각각 exact backing link1/unlinked0·오류0·16hook kernel/BPF missed0·trace60FD/export2FD 정리다.
root2/16KiB 요청·정상 RM duplicate1·FD duplicate1이며 크기를 실제 physical bytes/page 수로
해석하지 않는다. 외부 전송/importer/peer·GPU VA/channel/mmap/연산/reset·새 host파일/Pod/RBAC/
mount/OS/제품/DB 변경0이다. 원래 OS final은 비연속89/88/pending1, 연속88/87/pending1·
Incomplete로 보존한다. heap/cache 제외·원문을0으로 덮기·host-heap-zero gate0다.
reviewed in-memory overlay이지 설치된 ARM 제품이나 공식 user S1/source 수용이 아니다.

## 미완료와 최종 회귀

[nv-dmabuf.c](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv-dmabuf.c)의
새 자기 exporter FD를 검증한 것이며 importer/peer attach/map/unmap·hardware drain·preexisting/
pool/deferred/firmware·전체 target graph 완전성은 남는다. local unmap 성공을 exporter/peer
전체 반환으로 일반화하지 않는다. nvos.h의 OS_DMA_BUF_PTR descriptor는 kernel client 전용이므로
사용자 FD를 kernel pointer로 바꾸어 전달하거나 새 kernel module을 도입하지 않는다.
기존 S1/end/fence/완전 host FD-VMA·실제 user GPU/중앙 정산과의 연결도 남는다.

관련29파일 **1723 수집/1723 실행/1723 통과·신규87**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1653 전후SHA 일치/기존1648 불변·전체0다.
raw ABI/응답 불변·모호한 status/body/출력 FD·부분 setup/duplicate/metadata·마지막 철회/
close 오류·fork/thread 소유권·23개 whole-probe fault×두 변형·기존 RM 경로/S1/physical/ALL을
검증했다. 예비177 통과·262 통과/1 실패(latch 수정 전)·수정 뒤264 통과는 최종에 합산하지 않는다.
JUnit/collection ID 합집합·누락/중복0·전후 SHA를 대조했고 양성 kernel port는 TEST와 구분한다.

후속 같은 설치 공식 사용자 TLS GET·제품4 Ready/restart0/runtime15 SHA·원래 Secret non-release/
PVC/DB UID/node boot/helper·Unknown180µC/Credit 차단/예약 active·source0/report 없음/release
false를 확인했다. 로컬 DB는 새 /tmp만·보존35DB/운영 SQL 접촉0·SQL001..062/uv.lock/원본11/
동결/서명/민감 dump와 oldGap 보존이다. RC source 고정 뒤 전체 회귀는 아직이며 이번 전체0다.

## 다음 필수 개발·시험

다음 **P1-O3/R2:** 실제 importer/peer·preexisting/pool/deferred 책임과 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증해 적격 반환 출처를 닫는다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 RM/DMA-BUF exporter 실험 반복·oldGap/Unknown 소급 해제0다.
