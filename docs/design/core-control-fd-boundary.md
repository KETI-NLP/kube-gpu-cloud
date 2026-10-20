# v0.807 — Core 참조 의미와 Unix FD 수명의 경계

기준 `2700e0f`/v0.806/schema062. [선행 정책/참조 계약](inherited-policy-replay.md). 새 회계기·source·권한·host 설치·Raw 포맷은 추가하지 않는다. 같은 copied-policy 진단에서 기존 native reference replay를 재사용하며, 구형 mode·원래 Raw·닫힌 S1 Gap을 보존한다.

## 닫힌 Core 분류

이름에 GET이 있다는 이유로 분류하지 않는다. 공개 handler와 호출되는 GPU-manager/boost-manager/confidential-compute 함수의 구현, SDK 선언과 실제 관측 ABI를 대조한다. 원래 native 호출의 성공 status 두 개·0x2a/32바이트 header·입출력 scalar 불변·flags0·canonical padding0·정확한 payload 크기를 요구한다.

| 원래 live resource class | control | payload bytes | Core 의미 |
| --- | --- | ---: | --- |
| root 0x41 | 0x1f0 SYSTEM_GET_FEATURES | 4 | resource query |
| root 0x41 | 0x214 GPU_GET_PROBED_IDS | 384 | resource query |
| root 0x41 | 0xa04 SYNC_GPU_BOOST_GROUP_INFO | 2244 | resource query |
| root 0x41 | 0x215 GPU_ATTACH_IDS | 132 | ID validation |
| root 0x41 | 0x288 GPU_GET_ACTIVE_DEVICE_IDS | 3076 | resource query |
| observed object 0xcb33 | 0xcb330101 SYSTEM_GET_CAPABILITIES | 6 | resource query |

root는 이미 관측된 live client generation에, object는 같은 client의 이미 관측된 live reference generation에만 연결한다. 뒤늦은 handle/class 조회나 퇴역 후 재사용으로 연결하지 않는다. 미지원 ABI·class·flags·입력 변경·실패·앞선 opaque·겹친 정책 변경은 기존 불확실성을 유지한다. `READS` 전역 whitelist를 확대하지 않는다.

## Unix wrapper와 부착

공개 `escape.c::RmGetDeviceFd`는 기본 `skipDeviceRef=true`이며 별도의 `0xfd0104 ATTACH_GPU`, `0xe00101 EXPORT_MEM`만 payload를 복사해 device FD 경로를 선택한다. 이 여섯 항목은 **이 함수의 기본 skip 경로**에 해당한다. 이 정적 route 사실을 기록하되 이미 열린 FD·REGISTER_FD 링크·다른 control의 보유·FD close/deferred 의무가 없다고 해석하지 않는다. 특히 실패한 별도 device-ref control도 refcount type을 FD close까지 남길 수 있다.

Core `0x215`는 probed ID 검증과 임시 nonpaged 메모리 처리만 한다. 실제 FD별 GPU 부착은 Unix `NV_ESC_ATTACH_GPUS_TO_FD(0xd4)`의 attached_gpus·device get/실패 put 경로에 있다. Core 반환, native Free, 프로세스 종료, 0xd4 관측 부재를 실제 부착/물리 반환/fence 증거로 쓰지 않는다. 진단의 Core metadata는 같은 원래 invocation/resource generation을 표시하지만 모든 FD 완결·physical/accounting 권위는 false다.

수집 frame22/255440바이트·33hook/57map/FD159는 변경하지 않는다. 새 원문 필드나 BPF lookup map 없이 COMMIT 뒤 의미 해석만 추가한다. 기존 v2 전송/archive/headACK·현재성/CAS·멱등성/불변 이력·중앙 원장/Credit 경로는 그대로다. 실제 제품 source/S1 및 중앙 ACK 수용은 별도다.

## 검증과 실제 경계

[검증 기록](../evidence/core-control-fd-boundary-2026-10-20.json)에 고정 source의 최종 관련 회귀 수집/실행/통과·신규 사례·정적 검사·오프라인 패키지·signed Raw 한도·원문 해시를 기록한다. 로컬 S1의 Core native bytes는 합성이다. SDK ABI probe는 실제 archive header를 host에서 컴파일한 고정 폭/포인터 없는 구조 검사이며 실제 ARM64 module/성공한 호출 대조와 구분한다. 초기 fixture include 누락·메타데이터 누락·로그 이름 충돌도 별도 보존한다.

같은 승인 cluster/node/helper/boot/module·기존 권한/mount를 실제로 재확인하고, 기존 observer와 원래 pidfd를 사용해 UID65532의 CUDA16KiB를 새로 실행했다. 자기 2GiB/64PID cgroup·FD·controller/sibling을 원복하고 정확한 자기 빈 cgroup만 제거했다. 원래 프로세스의 양성 종료 뒤 private Raw file+directory fsync ACK 후에 해석했다. 이것은 제품 source/S1/headACK나 전체 GPU 정산의 수용 증거가 아니다. 제품6/설치770payload·46파일/기존22prefix를 보존한다.

새 native404/task4 Raw에서 PID 정책2건과 Core6건(call8..13)을 결속했다. 같은 class0xcb33의 원래 object generation7과 root generation4를 구분한다. **관측 참조는1·퇴역 확정0**이다. 다음 call15의 성공 Free는 관측된 object와 다르며 기존 `missing-object`/후속 불확실성을 유지한다. 이를 성공한 물리 반환이나 자원 부재로 만들지 않는다. descriptor18/참조0·virtual route18/참조0, 외부 위임/FD/VMA·미관측 backing·cached ProcID·전체 GPU 의무는 남아 있다.

Unix 지점은 별도로 disabled perf entry/return 등록과 자기 FD 정리만 시험했다. `nvidia_open`, `nvidia_close`, `nvidia_dev_get`, `nvidia_dev_put`, `nvidia_unlocked_ioctl`은 등록 가능했다. 정확한 이름 `nvidia_ioctl`, `RmGetDeviceFd`는 현재 module symbol/ftrace에 없었다. 인라인/변형의 정확한 compiled 경계는 추가 검증 대상이다. 이 qualification은 BPF/link/활성 sample/Unix payload 수집0이며 실제 FD 수명 증거가 아니다.

## 다음 필수 개발·시험

P1-O3/R2-A의 다음 첫 항목은 **native 미관측/idempotent Free 계약**이다. 공개 build는 `RS_COMPATABILITY_MODE=1`이고 `serverFreeResourceTreeLockAndFindResource`는 없는 resource에도 NV_OK를 반환할 수 있다. 현재 call15를 곧바로 손상으로 취급하는 과도한 조건과, 반대로 실제로 없었다고 추정하는 잘못을 모두 피해야 한다. 관측 참조와 미관측/외부 수명 의무를 분리하고, 중복 Free·root/object 재사용·실패·중첩·현재성·재시작·원래 Gap 불변을 시험한다. 성공 status만으로 기존 Unknown/Credit/slot을 해제하지 않는다.

이어 정확한 `0x202` 및 REGISTER_FD/OS-event/map semantics와 `nvidia_unlocked_ioctl`/open/close/device get-put의 원래 FD generation·refcount/rollback·close/deferred 경계를 결속한다. 수집 원문은 같은 S1에서 내구 COMMIT/현재성/재전송/headACK에 연결하며 실제 기존 client cached ProcID를 worker 숫자로 대체하지 않는다. 필요한 새 실제 관측을 검증한다.

그 뒤 공식 같은 설치 source/S1/Raw/headACK·user cut/원래 pidfd 종료 → 독립 전체 allocation/end/fence/whole GPU live source → 동일 사용자 LWS 비영 중앙 usage/release·원장·Credit 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수를 완료한다. 첫 팀 사용 배포판은 아직 미완료다.
