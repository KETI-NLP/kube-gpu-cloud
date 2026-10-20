# Subdevice Core 조회와 legacy READS 우회 차단

v0.813 / schema062. 기준 `7c37dd3`(v0.812). 기존 native/policy replay와 actor/S1 COMMIT, v2 전송/archive/headACK를 재사용한다. 새 source·회계기·hook·wire·host 설치·권한은 만들지 않는다. 구현은 관측된 **원래 live class0x2080 generation**과 정확한 성공 NVOS54 header32byte, 불변 입력 scalar, command/payload 크기를 함께 요구한다. 출력 내용이나 전체 Unix FD/GPU 수명은 추정하지 않는다.

## 확정한 여섯 계약

| Command | Inline payload | 확인한 host 경로와 남는 경계 |
| --- | ---: | --- |
| 0x20801303 FB_GET_INFO_V2 | 1028 | `_kmemsysGetFbInfos`: MIG/heap/HAL별 조회, 미처리 selector는 vGPU/GSP RPC 가능. 실제 selector·출력·선택 HAL/firmware 실행은 미관측 |
| 0x2080014a GPU_GET_GID_INFO | 268 | `gpuGetGidInfo`: UUID 캐시 초기화 및 일시 문자열 할당/해제 가능. kernel-wide no-op이나 GPU 부재 증거가 아님 |
| 0x20800102 GPU_GET_INFO_V2 | 564 | `getGpuInfos(..., NV_TRUE)`: hardware 허용 경로, SMC 조회·미처리 selector의 physical RPC 가능. cached-info 대체가 아님 |
| 0x20801701 MC_GET_ARCH_INFO | 16 | chipInfo/pmcBoot0의 architecture·implementation·revision 조회. 제품/GPU 이름에서 출력이나 분기를 합성하지 않음 |
| 0x20801801 BUS_GET_PCI_INFO | 16 | PCI family 확인 후 기존 ID metadata 조회. PCI 존재·현재 사용 가능·반환 증거가 아님 |
| 0x20801803 BUS_GET_PCI_BAR_INFO | 200 | 기존 BAR metadata와 정렬된 배열 조회. BAR mapping·FD/VMA·반환 수명은 미관측 |

모든 항목은 `RmGetDeviceFd`의 default skip-device-ref 경로다. 이 사실만으로 기존 FD 등록/alias/held reference·rollback·지연 정리나 physical/GSP 수명이 없다고 해석하지 않는다. 모든 `physical_authority`, `accounting_eligible`, `complete_Unix_FD_lifetime`은 false다. 이전 Device의 Host SOC pointer-width 초기화/선택 HAL·output extent 미확인도 그대로 남는다.

## GET 이름을 허용 근거로 쓰지 않는다

`BUS_GET_INFO_V2(0x20801823/420byte)`는 `getBusInfos`에서 PCIe 오류 `*_CLEAR` selector를 받아 RPC 또는 PCIe 처리로 전달할 수 있다. 현재 Raw는 payload selector를 수집하지 않는다. 따라서 이 명령을 통째로 조회에 넣지 않고, 성공해도 미분류 구간과 뒤의 불확실성을 보존한다. 가까운 V1 pointer ABI·PERF_BOOST도 허용하지 않는다.

실제 다음 call34는 **class0x2081 BinaryApi / control0x20810108 / payload992**다. 공개 `binapiControl_IMPL`은 virtual이면 API_CONTROL RPC, FW_CLIENT이면 physical RMAPI Control로 원래 command/payload를 전달한다. per-command 공개 schema·효과를 확인하지 못한 상태에서 숫자 prefix·크기·성공 status만으로 query/no-op을 만들지 않는다. 이 호출을 건너뛰어 뒤의 알려진 조회나 Free를 확정하지 않는다.

## 기존 번호 기반 READS로 빠지지 않는 엄격 경로

기존 legacy inventory는 GID/GPU_INFO를 command 번호만으로 READS에 포함했다. 그 역사적 record와 전역 READS 집합은 보존한다. 단, 명시 policy replay에서 정확한 Core 계약의 command가 선택되면 `requires_core`로 **원래 live class 또는 ABI 검사 실패 후 legacy READS fallback을 차단**한다. 누락·퇴역·다른 class·크기·flags·header 오류가 이후 Free로 씻기지 않는다. 원래 세대 없이 늦게 채택하거나 닫힌 Gap을 재개하지 않는다.

기존 Core13 tuple은 모두 보존하고 정확한 여섯 tuple만 추가했다. 자동 parameter ID에서 마지막 CB33 항목 위치가 이동하므로 번호가 아닌 인자 tuple도 별도 비교한다. 새로운 독립 physical/fence producer나 회계 경로는 없다. `OriginalGPUReleaseSources`의 불완전 RM inventory 차단도 유지한다.

## 검증과 실제 증거의 구분

합성 material은 원래 S1 COMMIT **전에만** 구성한다. class/ABI·실패/경쟁·원래 참조/duplicate/퇴역/재사용·이전 opaque·정책 겹침을 검증한다. 동일 actor의 COMMIT/CAS·현재 권한 철회·fork·commit 불확실성·닫힌 Gap과 새 /tmp PostgreSQL/API/archive의 ACK 유실·키 없는 재시작·동시 중복·비영 Credit hold/예약/quota 불변을 시험한다. 보존35DB는 접근하지 않는다.

공개 R580.178.04 archive SHA256 `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`의 SDK/header·generated dispatch·host handler·Unix wrapper/BinaryApi30파일을 수정 없는 archive bytes와 대조했다. LOCAL 및 현재 Spark ARM64 C ABI 단언19개(class1/command6/sizeof6/offset6)를 검사했다. ARM64 검사는 stdin `cc -fsyntax-only`이며 GPU/BPF 실행·host 설정 변경이 아니다. firmware 내부 body나 실제 selector·HAL 실행의 증명으로 확장하지 않는다.

**새 실제 GPU 수집이 아니라 v0.811 봉인 Raw의 파생 재생**이다. v0.812 대비 Core12→16은 FB call30/31·GID32 및 기존 Device virtualization33이다. 나머지 신규 네 계약의 실제 실행 수용을 주장하지 않는다. 원래 reference4(세대7/20/28/29), 퇴역 확정0, Free15 의무1/missing-object1, 외부 수신자2, opaque/failed63은 유지하며 uncertain313→309다. 다음 미분류는 위 BinaryApi call34다. 원본 bytes/hash·원래 Gap·제품 source/S1/중앙 ACK는 바꾸지 않았다.

최종 관련 수집/실행/통과, 준비 실패와 보존·offline build·호환·wire 예산은 [검증 기록](../evidence/subdevice-core-queries-2026-10-20.json)에 구분해 기록한다. 전체 회귀와 첫 배포판 수용은 미완료다.

## 다음 필수 개발·시험

BinaryApi call34의 정확한 공개/firmware 경계에서 원래 입력 출처·payload와 실제 dispatch를 확보할 수 있는지 검증한다. 확인할 수 없는 command는 미분류로 보존하며 query로 승격하지 않는다. BUS 조회가 필요하면 CLEAR selector와 분리되는 원래 payload 계약부터 검증한다. FD alias/held reference·동시 등록/close·rollback·OS-event/map, 전체 cached-client/driver/GSP 수명과 독립 allocation/end/fence를 계속 연결한다.

그 다음 순서는 동일 공식 설치의 source/S1/내구 Raw/headACK·원래 user cut/pidfd 종료 → 독립 적격 증거와 같은 사용자 LWS의 비영 중앙 usage/release·원장·Credit 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. 조회 분류 수 증가만으로 이 순서의 완료를 대신하지 않는다.
