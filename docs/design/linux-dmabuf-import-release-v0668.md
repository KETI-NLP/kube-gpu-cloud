# v0.668 — DMA-BUF FD importer의 같은 객체 해제와 두 참조 순서

기준 `17fc241` / 개발 v0.668 / schema062. 제품 source7b63306/image657 유지.
[실제·LOCAL 증거](../evidence/linux-dmabuf-import-release-v0668-2026-10-16.json). 실제 사용자 GPU·전체 target 반환·중앙 비영 정산·첫 팀 배포판은 미완료다.

## 사용자 FD 경로와 단회 import

NVIDIA580.178.04 [nvos.h](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/common/sdk/nvidia/inc/nvos.h)의
`NV_OS_DESC_MEMORY_ALLOCATION_PARAMS`40bytes/class0071과 descriptor type4(OS_FILE_HANDLE)를 사용한다.
[osmemdesc.c](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/arch/nvalloc/unix/src/osmemdesc.c)는
이 descriptor를 signed32 FD로 검증한 뒤 `nv_dma_import_from_fd`로 보낸다. kernel client 전용인
type5 DMA_BUF_PTR 또는 type6 SGT_PTR로 사용자 FD를 kernel pointer인 것처럼 전달하지 않는다.
새 kernel module·새 host 권한/설치물0이다.

새 `OwnDMABufImport`는 원래 verified `OwnDMABufReferences`의 자기 FD/inode·같은 owner/
session/current/control FD를 고정한다. 두 현재성 검사 사이의 session 변경도 거절한다.
자기 목적 root/device0x1001/new0x1003·typeDMA6·flags0x8000·PCI/noncontiguous/CACHED attr0x2A000000·
GPU cache attr2=8·16KiB만 고정한다. 기존 GET/metadata allocation whitelist를 넓히지 않고
기존 `_ioctl`의 Alloc/0x2B와 정확한 공개 body를 사용한다. 사용자/CPU/GPU VA·mmap·channel·연산0이다.

I/O 전에 attempt를 소비하며 status/header/body·사전/사후 현재성/신원을 확인한 뒤만 created다.
응답 유실·철회·잘못된 descriptor/body·root 변경에서 재import하거나 발견한 handle을 채택하지
않는다. 이미 소유한 목적 root의 기존 consume-before-free finally가 불확실한 새 handle까지
정리하는 컨테이너다. root0 자체를 양성 반환으로 취급하지 않으며 별도 관측이 필요하다.

## 같은 import 객체의 관측

명시적 `rm_dmabuf_import` mode는 공개
[nv-dmabuf.c](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv-dmabuf.c)의
`nv_dma_import_from_fd`(6인자, 마지막 output**) 성공 status와 같은 opaque 객체의
`nv_dma_release_dma_buf` 첫 인자/void 복귀를 연결한다. import private 구조는 읽지 않는다.
private thread32/object32 map에 원래 device·입력 FD·creator PID/TID를 보존하고 phase1/2/3·
전체 capture capacity1024·중복/ABA/부분 setup/누락·current/scope/읽기 경쟁을 검사한다.
다른 thread/cgroup에서 같은 객체를 해제해도 원래 키에만 연결한다. FD/PID/주소는 보고하지 않는다.

새 `RMDMABufImportTrace.sample_for_import`는 같은 owner/current의 원래 importer에만 원문 map을
대조하며 수치/양성 반환 개수와 false 권위를 출력한다. 기존 public DMA unmap이나 page free
counter와 같은 값이라는 이유로 객체를 연결하지 않는다. 기존 **32 bytecode SHA 불변**·새4개만
추가다. `import_dmabuf=True`는 기존 DMA-BUF/page/DMA 모드를 요구하고 `importer_last=True`는
import를 요구한다. 기본 출력은 유지하고 새 결과는 `DMA_BUF_import`에 분리한다.
exporter-only 보고의 `imported_or_peer_mapping_tested=false`는 그 컴포넌트의 경계라 그대로다.
새 S1/source/key/회계기·ALL/physical issuer·중앙 usage/release/원장/Credit/SQL 변경0이다.

## 초기 거절과 수정

처음 실제 class0071 import는 성공했으나 관측 코드가 output을 7번째 slot에서 읽어 첫 snapshot의
entry/return/error 검사를 통과하지 못했다. remote exit1·실패 stdout/stderr/intent/current와 이전
소스는 private 경로에 보존했고 성공/반환 fact로 올리지 않았다. finally 정리 시도·프로세스 종료를
확인했으나 그 실패에 대해75FD clean report가 생성됐다고 주장하지 않는다.

공개 함수는 **6인자·6번째 output**임을 수정했고, TEST의 7번째 slot을 poison으로 둬 같은
오류가 정상 fixture로 숨지 않도록 했다. 공개 source signature/해시도 독립 대조한다. 초기 겹침
시험의 잘못된 output slot fixture와 wrapper compile 단계 구문 오류(외부 효과0)도 최종 성공과
구분한다. 아래 최종 두 실행은 새 자기 메모리·새 output 경로이며 모든 module SHA가 최종과 같다.

## 실제 결과와 영향

기존 helper/node/boot/현재 권한·Ready4/원래 DB UID·RO host root·고정 kernel7.0.0-1019-nvidia/
driver580.178.04/module SHA/build-id/srcversion·normal ftrace8을 확인했다. RO preflight는 인자
수정 전의 FD 효과0 호환 확인이며 최종 실행 수용으로 표시하지 않는다. 두 최종 실행은 **모두
16KiB 비연속 메모리**이며 `noncontiguous`/`contiguous`라는 legacy private 디렉터리 이름은
각각 importer-first/importer-last 순서 선택자일 뿐 물리성 변형이 아니다(실제 flags/intent 대조).

| 순서·확인 단계 | 원래 page pending | DMA pending | importer pending / 양성 release |
| --- | --- | --- | --- |
| importer-first: source root 종료 | 1 | 2 | 1 / 0 |
| importer-first: importer root 종료 | 1 | 1 | 0 / 1 |
| importer-first: 마지막 exporter FD 종료 | 0 | 0 | 0 / 1 |
| importer-last: source root 종료 | 1 | 2 | 1 / 0 |
| importer-last: exporter FD2 모두 종료 | 1 | 2 | 1 / 0 |
| importer-last: 마지막 importer root 종료 | 0 | 0 | 0 / 1 |

각 sample은 원래 input FD/creator에 연결된 import1·같은 release 개수를 보존한다.
각각 page1/DMA2 중 원래 backing link1과 imported SGT의 unlinked1을 그대로 남긴다. 이를 모두
linked/반환으로 정규화하지 않는다. 오류0·20hook kernel/BPF missed0·각75 trace FD/export2FD
정리다. 기존60FD/16hook에 공개 import/release4hook·15FD만 추가했다. root2·자기 FD import1이며
정상 RM duplicate는0이다. 외부 process/peer·GPU VA/channel/mmap/연산/reset·새 host파일/Pod/
RBAC/mount/OS/제품/DB 변경0이다. 원래 OS는 두 경우98/97/pending1·Incomplete로 보존한다.
heap/cache 제외·host-heap-zero gate·원문0 덮어쓰기0이다.

## 최종 검증과 남는 경계

관련31파일 **1888 수집/1888 실행/1888 통과·신규165**·경고 총16회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1657 전후SHA 일치/기존1650 불변·전체0다.
파일 FD와 kernel pointer 구분·원래 session/현재성·변조/응답 유실/철회·root finally·public
6번째 슬롯/void free·겹침/다른 namespace/중복/ABA/누락/재시작 거절·CFG·28부분 setup·coverage/
snapshot 경쟁·두 whole-probe 순서/실패와 기존 S1/physical/ALL을 검사했다. 예비515·424통과/1실패·
425·최종 직접429 통과는 최종에 합산하지 않는다. TEST 양성과 실제 두 component를 구분한다.

이것은 같은 GPU/같은 process·다른 자기 root의 FD importer이지 외부 peer·foreign exporter/
process·preexisting/pool/deferred/firmware·완전 target graph 검증이 아니다. importer release가
성공해도 exporter backing이 남고 FD가 없어도 importer가 남는 것을 대조했지만, 모든 실제 user
자원을 포괄했다거나 hardware drain/원래 S1/end/fence/완전 host FD-VMA를 입증한 것은 아니다.
최종 사용자 GPU 계산·중앙 비영 정산·다중노드/P2/P3/RC는 여전히 남는다.

후속 공식 사용자 TLS GET·제품4 Ready/restart0/runtime15 SHA·원래 Secret non-release/PVC/DB UID/
node boot/helper·Unknown180µC/Credit 차단/예약 active·source0/report 없음/release false를
확인했다. 로컬 DB는 새 /tmp만·보존35DB/운영 SQL 접촉0·SQL001..062/uv.lock/원본11/동결/역사적
서명/민감 dump·oldGap 보존이다. RC 고정 source 뒤 전체 회귀는 아직이며 이번 전체0다.

## 다음 필수 개발·시험

다음 **P1-O3/R2:** 실제 외부 peer·preexisting/pool/deferred 참조와 원래 target graph 완전성·owner 상실/경쟁/재시작을 검증한다. 같은 원래 S1/current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK→기존 중앙 비영 정산/다중노드→같은 P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 exporter/importer 순서 시험 반복·oldGap/Unknown 소급 해제0다.
