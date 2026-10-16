# v0.665 — 같은 backing 페이지·DMA mapping/unmap·contiguous 실제 연결

기준 `2f7a355` / schema062. 제품 source7b63306/image657 유지.
[실제/LOCAL 증거](../evidence/rm-page-DMA-lifecycle-v0665-2026-10-16.json). 실제 사용자 GPU·전체 target 반환·중앙 비영 정산·첫 배포판은 미완료다.

## 계약과 구현

NVIDIA580.178.04 공개 [nv-dma.c](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv-dma.c)의
map_alloc은 여섯 번째 public void**의 backing 입력을 성공 뒤 mapping 출력으로 바꾼다.
unmap_alloc은 네 번째 public void**에 같은 mapping을 받으며 반환 NV_STATUS도 성공해야 한다.
반환 status를 pointer로 오해하거나 unmap 뒤 바뀐 slot을 다시 읽어 객체를 재식별하지 않는다.
입출력 slot8bytes 외에 backing/dma_dev/private 구조체의 필드·참조수·페이지 주소를 읽지 않는다.

generator의 명시적 `rm_dma`만 thread48/object32 map을 사용한다. public 출력 mapping과 원래
device/count/backing identity를 원래 capture에 보존한다. 생성은 원래 cgroup subtree로 선택하고
다른 thread의 같은 unmap도 원래 device/count와 대조한다. phase1/2/3·capacity1024·NV_STATUS·
중첩/중복/재사용/누락·부분 setup·miss/link/current/scope/읽기 경쟁을 거절한다. 주소는 private map과
observer 메모리에만 있고 보고·원문 저장0이다. foreign NULL unmap은 추적할 nonnull mapping이
아니므로 채택하지 않으며 원래 pending을 성공으로 바꾸지 않는다. 기존 **28 bytecode SHA 불변**이다.

새 `RMDMAMapTrace`와 `linked_sample`은 같은 원래 owner/current callback/CPU/cgroup의 페이지 map과
DMA map만 연결한다. private backing key의 exact 일치 개수만 보고한다. 같은 count/다른 key·외부
scope·불안정 snapshot은 연결되지 않는다. null/unlinked/preexisting 입력은 명시적으로 남긴다.
두 positive 반환이 같은 sampled stage까지 완료됐음을 뜻하며, 두 함수의 정밀 이벤트 시각/선후를
별도로 입증했다고 주장하지 않는다. 전체 DMA/실행/회계 권위는 false다.

별도 closed `RMContiguousPagesTrace`는 같은 public ABI의 contiguous 함수와 전용 profile을 쓴다.
[nvos.h](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/common/sdk/nvidia/inc/nvos.h)의
PHYSICALITY 비트만 바꾸는 명시적 bool로 자기 request16KiB·CACHED/NO_MAP을 유지한다.
임의 flags/size/path/function 입력0·기존 생략/default 출력과 `abi()`는 유지한다. 기존 probe의
ExitStack·root/FD 단회 정리를 재사용하고 DMA는 page 관측을 동반해야 한다. 새 source/key/
accountant·S1/actor/ALL/physical issuer·중앙 usage/release/원장/Credit/SQL 변경0다.

## 실제 결과와 승인 영향

같은 기존 helper/node UID/boot/현재 권한·Ready4·원래 DB UID·RO host root와 exact
kernel7.0.0-1019-nvidia/driver580.178.04/module SHA/build-id/srcversion·normal ftrace6을 RO 확인했다.
두 실험은 **순차** 실행했다. 각각 자기 root2/16KiB request/duplicate1·normal own FD 등록이며
DMA15FD를 더해60 transient trace FD/16 normal hook을 사용·정리했다. contiguous 변형의 차이는
public PHYSICALITY 비트와 선택한 page wrapper뿐이다. 요청16KiB는 고정하며 실제 physical page/byte 수를 검증한 것으로 표시하지 않는다.
새 Pod/RBAC/mount/host 파일/상주 observer/OS/제품/DB 변경0·GPU VA/channel/mmap/연산/export/reset0다.
reviewed in-memory overlay이며 실제 ARM 제품 설치나 정식 user grant 수용이 아니다.

| 각 순차 실험의 동일 backing↔DMA | page 생성/free | DMA 생성/unmap | exact backing link |
| --- | --- | --- | --- |
| noncontiguous: 첫 root 해제 뒤 | 1/0 | 1/0 | 1 |
| noncontiguous: 마지막 shared root 해제 뒤 | 1/1 | 1/1 | 1 |
| contiguous: 첫 root 해제 뒤 | 1/0 | 1/0 | 1 |
| contiguous: 마지막 shared root 해제 뒤 | 1/1 | 1/1 | 1 |

각 실험 전/후 오류0·16hook kernel/BPF missed0·unlinked0·같은 backing에 positive page free/
local unmap1·각60FD 정리다. 마지막 FD close 뒤에도 같은 phase3이다. source root 종료/FD 부재가
아니라 같은 객체의 양성 반환을 관측했다. request 크기를 실제 physical page 수/bytes로 해석하지 않는다.
원래 OS 관측은 각각69/68/pending1,68/67/pending1·Incomplete 그대로다. heap/cache 추정 제외0다.

## 수용하지 않은 경계

공개 소스의 imported SGT 경로는 exporter가 mapping을 관리하는 경우가 있다. **로컬 unmap 성공은
exporter/peer/MMIO/hardware DMA 전체 반환 증명이 아니다.** 이번 실제 입력은 여기서 새로 만든
자기 backing의 두 변형이며 imported/exported/preexisting/pool/deferred/firmware·일반 target graph
완전성을 주장하지 않는다. 같은 S1/end/fence/완전 host FD-VMA·qualified return source·실제 user GPU/
중앙 정산은 아직 연결하지 않았다. 관측·404·종료·서명/ACK로 해당 경계를 대체하지 않는다.

## 최종 검증과 보존

관련27파일 **1538 수집/1538 실행/1538 통과·신규191**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1649 전후SHA 일치/기존1641 불변·전체0다.
public 슬롯/NV_STATUS/device-count/동시 thread·누락/중복/ABA/부분 setup/CFG·정확한 backing 연결/
외부 scope/읽기 경쟁·contiguous flags/단회 root-FD 정리·기존 S1/actor/physical/ALL을 검사했다.
TEST kernel 긍정과 위 실제 두 component는 구분한다. 예비355/289/191 통과는 최종에 더하지 않는다.
처음부터8개의 독립 fresh fixture로 실행했고 source와 JUnit ID 합집합·중복/누락0을 대조했다.

후속 같은 설치 공식 사용자 TLS GET/Ready4/restart0/runtime15 SHA·원래 Secret non-release/PVC/
DB UID/node boot/helper·Unknown180µC/Credit 차단/예약 active·source0/report 없음/release false를
보존했다. 로컬 DB는 새 /tmp만·보존35DB/운영 SQL 접촉0·SQL001..062/uv.lock/원본11/동결/서명/
민감 dump·원래 Gap 보존이다. 전체 프로젝트 회귀/RC·첫 배포판은 미완료다.

## 다음 필수 개발·시험

다음 **P1-O3/R2:** target의 imported/exported/preexisting/pool/deferred 참조와 exporter 책임을 실패/경쟁/재시작에서 검증하고, 같은 원래 S1/current/end/fence/완전 FD-VMA·실제 user GPU→기존 중앙 비영 정산/다중노드→같은P2/P3/RC·고정 source 전수로 연결한다. 완료한 자기 page/DMA 실험·OS/lock 진단을 반복하거나 부분 ALL/관측만으로 oldGap·Unknown을 소급 해제하지 않는다.
