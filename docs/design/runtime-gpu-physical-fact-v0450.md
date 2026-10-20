# v0.820 — 종료 전 driver witness와 물리 fact v2

v819의 LOCAL 재현은 Close 이후 처음 확인한 inventory로 과거 Close의 `ended_at`를 물리 `released_at`로 쓰는 패턴을 허용했다. 실제 GPU의 늦은 반환이나 잘못된 pilot 정산을 관측한 증거는 아니다. 새 생산 경로는 이 소급을 거절한다. 기존 중앙 wire/usage/release·원장/Credit·SQL062·현재 권한·독립 source·CAS는 바꾸지 않는다.

## 종료 시각 이전 관측의 내구 결속

같은 original allocator가 기존 end/deny/claim/현재 권한을 확인한 뒤, 등록된 concrete `OriginalGPUDriverInventory`의 ALL quiescent 관측을 읽는다. 같은 owner·GPUMap·원래 method·provider slot을 검사하고 driver session cleanup 이후 전체 host end를 다시 읽는다. 마지막 현재 권한/slot 검사를 거쳐 **그 이후 시각**으로 Close를 만든다. `driver_witness`는 `profile=runtime-gpu-preclose-driver-witness/v1`, `inventory`, `infrastructure`의 닫힌 객체이며 같은 signed `GPUAllocationClose` payload 안에 원자적으로 commit된다. witness만의 성공 flag·외부 caller fact·시각 입력은 없다.

witness codec은 원래 Open의 creator SHA, scope, 해당 실행의 device coverage 및 기존 ALL quiescent 조건을 대조한다. 불완전/지원 안 됨/읽기 실패/교체이면 fresh Close를 기록하지 않고 원래 Open·claim·시간·이력을 유지한다. 실패 뒤 새 관측이 적격해지면 그 관측 이후 새 Close 시각을 사용한다. journal commit 전 실패와 commit 후 응답 유실을 구분하며, 이미 commit된 Close는 새 driver 호출 없이 witness·시각·원문 그대로 복구한다.

driver가 없거나 명시 RM 진단인 기존 logical Close는 여전히 가능하다. 그 Close에는 witness를 나중에 덧붙이지 않으며 새 물리 fact를 만들 수 없다. 새 host observer·hook·driver reset·권한·GSP/global queue 필수화를 추가하지 않는다. 선택한 기존 capture의 불완전 관측을 버리거나 반환 권위로 승격하지도 않는다.

## 물리 fact v2·역사 원문 호환

새 concrete 생산자는 `runtime-gpu-physical-release-fact/v2`를 기록한다. Close 안의 선행 witness가 필수이며, 새 current inventory가 같은 declaration/library SHA·mapping SHA·observer PID/creator SHA·infrastructure 정책인지 검사한다. 기존 독립 end/fence/전체 FD-VMA/current/native 검사를 계속 수행한다. 안전한 외부 host census 변화는 기존처럼 허용하고 global host freeze를 요구하지 않는다. S1 내부 profile만 버전이 올라가며 중앙 `release-authority-fact-v1` wire와 독립 physical source 등록 profile은 그대로다.

역사적 v1 physical fact와 witness 없는 Close의 signed bytes는 수정하지 않고 replay/committed-raw 회수할 수 있다. replay·ACK는 새 live/native 권위가 아니다. 새 fact와 아직 완료되지 않은 claim CAS의 fresh physical 검사에는 선행 witness가 필요하다. 이미 완료된 claim result의 멱등 이력 재조회는 새 CAS나 fact가 아니다. 새 source/epoch/프로젝트로 옛 누락을 소급하거나 Unknown·Credit을 해제하지 않는다.

아래 v450 시험/제품 버전/다음 작업은 이력이다. 실제 수용 수준과 현재 순서는 최신 status/04를 우선한다. 이번 LOCAL 보정은 exact580 backend의 실제 적격성·원래 실제 source/S1·독립 반환/fence·사용자 LWS 비영 정산 수용이 아니다.

# v0.450 이력 — original ALL driver·독립 physical 원문·공식 세 source 연결

기준 `275fc4e449c5d0bf9a23613269797ba755325de5`/개발450/schema062.
[현재 상태](status.md)/[검증](../evidence/runtime-gpu-physical-fact-v0450-2026-10-08.json).
이번 증분은 로컬 계약·실행 가능한 구현·시험이다. 실제 제품435/node436과449 actual 지원 확인은 보존 이력이다.
실제 설치/driver 반환 권위·사용자 LWS 비영 정산·멀티노드·P2/P3/RC 수용과 첫 배포판 완료는 아니다.

## 원래 driver 신원과 ALL 조회

`OriginalGPUDriverInventory`는 기존 original creator의 CAS slot과 같은 infrastructure custody를 사용한다.
boot/node/cluster·전체 GPUMap·root-owned canonical library/full ELF SHA·held FD/inode·driver version·원래 PID/namespace를 고정한다.
함수 ABI/원래 C function object와 실제 executable mapping inode도 확인한다. `dlopen`의 재사용 FD 경로 cache를 출처로 믿지 않는다.
library는 실행 bit/0600을 강제하지 않는다. root 소유/non-writable ELF를 bounded stream으로 완전 hash한다.
GPU UUID/minor/count와 원래 device metadata를 대조한다. library/driver/device/creator 교체를 adoption하지 않는다.

NVML `GetRunningProcessDetailList`의 **ALL mode3**만 사용한다. compute+graphics 부분 목록의 합집합이나 count-only NULL query는 없다.
전체 mapping의 모든 full GPU를 bounded array로 조회한다. count 변화/부분/unsupported/unreadable/초과/MIG/unavailable memory는 deny한다.
새 observer/daemon/reset/driver 설정 변경은 없다. 같은 original creator가 read init/query/shutdown하고 init 직후 신원 소실에도 원래 shutdown을 사용한다.
실패한 관측을 빈 inventory로 바꾸거나 새로운 library/session으로 재시도하지 않는다.

관측되는 process는 원래 creator 자신 또는 명시된 original infrastructure의 **정확한 GPU major/minor**여야 한다.
그 process의 used/protected memory는0이어야 한다. unknown PID/root/name/다른 major의 같은 minor/다른 GPU/MIG는 허용하지 않는다.
이 metadata codec과 빈 inventory 자체는 물리 반환 권위가 아니다.
전체 framebuffer used/free가0이어야 한다는 조건은 추가하지 않았다. OS-managed NUMA memory와 process ownership을 혼동하지 않는다.
[NVIDIA device query 계약](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html),
[공식 ALL ABI](https://raw.githubusercontent.com/NVIDIA/go-nvml/main/pkg/nvml/nvml.h).

## 원래 end와 독립 source를 함께 사용하는 생산자

`OriginalGPUPhysicalReleaseFactIssuer`는 기존 allocation issuer/Closed/retained claim·원래 root/member kernel custody를 요구한다.
live Close는 `inspect_end`, 명시 retired Close는 `inspect_retired_end`다. live 읽기 실패를 retired/없는 path 성공으로 바꾸지 않는다.
retired는 원래 pidfd의 positive exit와 원래 member Empty/Retired inode를 요구한다. Empty에는 원래 deny program이 계속 필요하다.
새 full-host protected FD/VMA census와 end proof를 driver query 전후 확인하고, 원래 설치/PID1/claim/source/current 권한을 다시 검사한다.
remote 등록 I/O 뒤에도 새 native 검사를 반복하며 원래 boundary/kernel/end/driver inventory는 같아야 한다.
안전한 foreign host census hash/task/FD 수 변화는 허용한다. 전체 host를 freeze하지 않고 마지막 census를 기록한다.

이 조합은 cooperating original runtime·명시된 full-GPU driver ALL 지원 범위의 witness 생산자다.
실제 지원 GPU에서 context-less VMM/queued work/DMA/부분 종료와 root/member 차단 수명을 검증해야 실제 source authority를 수용할 수 있다.
local TEST C ABI/원래 형식 객체/signed fixture를 actual source 등록 권위로 승격하지 않는다.

physical source는 allocation과 다른 source ID/principal/public key여야 하며 같은 scope/devices/authority binding을 가진다.
native journal key와 release key도 다르다. 원래 bootstrap/native installation descriptor·session·sequence/hash를 고정한다.
`released_at`은 기존 Closed의 ended_at, `checked_at`은 현재 native 검사 뒤 시각이다. allocation/end 시각이나 deadline을 임의 변경하지 않는다.

## 기존 내구 원문·중앙 경로

새 닫힌 `GPUPhysicalReleaseFact` record는 기존 signed native journal에 outbox보다 먼저 commit된다.
기존 private release 엔진의 exact class registry에 세 번째 concrete class만 추가했다. generic callback/capability factory는 없다.
기존 outbox/head/lookup-before-retry/ACK와 source 철회·현재성 심사를 재사용한다. 새 SQL/key/회계 DB/중복 accountant는 없다.
commit 전후 응답 유실·same-clock 경쟁·source 재열기는 원래 committed raw만 복구한다.
원래 driver handle이 닫혀도 committed raw 복구는 가능하지만 fresh fact는 불가능하다. whole-owner/새 epoch로 과거 사실을 재구성하지 않는다.
내부 기존 mTLS에 `release-physical`/`release-physical-recover`를 추가했다. 요청은 기존 operation/target SHA/custody SHA 세 필드뿐이다.

raw/ACK/status의 accounting/release/settlement/execution authority flags는 false다.
중앙 existing release 심사는 모든 allocation·독립 deadline/fence/physical 사실·등록/현재성/권한을 같은 UoW에서 다시 심사한다.
Unknown·GPU claim·예약·Credit hold·quota·호출 slot을 source ACK/timeout/SQL로 해제하지 않는다.
원래 claim은 이 증분에서도 유지한다. 후속 정상 claim 반환은 **중앙 수용된 정산의 현재 receipt/CAS/불변 이력**과 연결해야 하며 ACK를 사용할 수 없다.

## 공식 trusted 시작 경로

host execution v3는 기존 v2 infrastructure에 `driver`와 세 independent release source 선언을 추가한다. v1/v2 계약은 유지한다.
세 source의 directory/key/registration/session은 분리되고 실제 principal/public key/source ID/token도 달라야 한다.
기존 allocator token과도 분리한다. 원래 creator slot에 부분 source 설치를 먼저 보존해 실패 뒤 key/epoch/다른 owner를 재생성하지 않는다.
`prepare_native`의 original allocation Open 뒤 원래 node/bootstrap에 concrete 세 issuer를 묶는다. 설치만으로 fact를 발행하지 않는다.
incoming RPC에 새 path/provider/긍정 bits/source 자격을 받지 않는다. 같은 target 재호출은 동일 source/issuer를 확인한다.
한 original execution/session을 다른 member로 재사용하지 않는다. 기존 사용자/팀/프로젝트 회계 경로와 별도 상태 권위는 만들지 않는다.

**실제 설치 전 남은 접근 경계:** v448 root device program은 managed parent와 명시된 세 infrastructure만 허용한다.
NVML은 driver device를 열므로 original creator가 그 경계 밖에 있으면 실제 root attach 뒤 init/query가 거절될 수 있다.
기존 toolkit helper의 exec 허가·SYS_ADMIN이나 이 local TEST ELF는 그 접근을 증명하지 않는다.
원래 observer를 pin하기 전 managed topology에 배치하거나, 정확한 original observer 신원/수명의 최소 device 접근을 root 정책에 연결해야 한다.
이미 pin한 creator를 이동/adopt하거나 root/name wildcard·foreign 서비스 중지·무제한 observer 예외로 해결하지 않는다.
이 경계의 실제 init/query/철회/재시작·FD/VMA 정리 실패 시험은 다음 필수 P1-O3다. 이번 v3 배선만으로 실제 설치 가능을 수용하지 않는다.

## 시험·보존과 다음 필수 티켓

local TEST ABI ELF와 실제 ctypes function mapping/locks·원래 pidfd/fork/signed SQLite/outbox/mTLS를 시험한다.
새 /tmp PostgreSQL과 기존 API에서 physical raw ACK/source 철회를 확인하고 usage/ledger 증가가 없음을 검사한다.
root/GPU/PID1/kernel의 긍정 증거는 명시적 TEST다. native closed decoder의 retired proof 시험은 실제 retired pilot 실행이 아니다.
최종 고정 소스·새 offline 설치물의 관련 통과 수와 전체 수집-only 수는 검증자료/최신 status에 따로 기록한다.
7제품31잠금 의존성 offline wheel은 TEST dependency/scripts bridge다. 공식 P2 설치/사용자 여정 수용이 아니다.
SQL001..062/uv.lock·원본11/동결45/native62·역사 원문과449 private91을 보존한다. 보존35DB 접촉0이다.

다음은 위 original observer의 root device 접근 경계를 구현·시험하고, 현재 중앙 적격/독립 source provenance와 **공식 v3 설치의 실제 root/member 집행·드라이버 실패/부분/종료/재시작**을 수용하는 것이다.
그다음 same 사용자 LWS/GPU 전체 반환·비영 중앙 정산·정상 claim lifecycle/멀티노드→same P2→P3/운영·복구·RC/최종 전체 회귀다.
이미 승인된 hostPID/AppArmor/명시 capabilities/RO root/RW platform-parent/system namespace 범위는 재질문하지 않는다.
NET 확대/foreign kill·GPU reset/Unknown 강제 해제/새 tenant·project 우회는 하지 않는다. 완료한 ALL capability probe나 로컬 source 연결을 새 티켓으로 반복하지 않는다.
