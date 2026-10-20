# Device 조회의 Core 참조 의미와 실제 원문 재생

## P1-O3/R2-A 증분

v0.812는 원래 live Device class0x80와 정확한 NVOS54 command/32byte header·payload 크기·성공 status·입력 불변 조건을 기존 native/policy replay에 연결한다. 새 source·원장·회계기·hook·전역 READS를 만들지 않는다. 기존 현재 권한/CAS·멱등성·S1 원문 COMMIT·archive/headACK와 과거 닫힌 Gap을 유지한다. 이것은 **Core 자원 참조 동작의 분류**이지 kernel 전체 no-op, 사용자 권한, 전체 GPU inventory 또는 반환 증명이 아니다.

## 한 묶음으로 검증한 계약

| Device control | 정확한 payload | 공개 handler·주요 제약 |
| --- | --- | --- |
| 0x801402 HOST_GET_CAPS_V2 | inline3 | IMPL의 `_kbusGetHostCaps`/`kbusGetDeviceCaps`, SOC의 초기화 분기를 모두 검토; 실제 HAL/출력 backing 범위 미관측 |
| 0x800292 GPU_GET_CLASSLIST_V2 | 804 | classList[200]·numClasses; `gpuGetClassList`는 suppression cache를 초기화할 수 있음 |
| 0x800280 GPU_GET_NUM_SUBDEVICES | 4 | numSubDevices 출력; 실제 수량·GPU identity를 원문에서 읽었다는 뜻이 아님 |
| 0x800289 GPU_GET_VIRTUALIZATION_MODE | 8 | mode·isGridBuild, padding 포함; 실제 mode 값 미관측 |
| 0x801307 FB_GET_CAPS_V2 | inline3 | `memmgrGetFbCaps`/`memmgrGetDeviceCaps`; cap 출력과 scrub-on-free 보장은 관측하지 않음 |
| 0x80170d FIFO_GET_CHANNELLIST | 24 | 입력 handle 배열·출력 channel ID 배열의 포인터; lookup 실패 ID를 담고도 NV_OK 가능 |

서로 다른 V1 pointer ABI, 가까운 command, 다른 resource class, 변한 header·flags/padding, 실패/비영 status는 허용하지 않는다. 0x801909는 `PERF_CUDA_LIMIT_SET_CONTROL`이라는 별도 상태 변경 명령이며 조회에 넣지 않는다. 기존 Core7 뒤에 단순 prefix/범위 whitelist를 두지 않고 총13개 정확 tuple을 유지한다.

여섯 명령 모두 공개 Unix `RmGetDeviceFd`의 default skip-device-ref 분기다. 실제 FD 참조를 얻는 별도0xfd0104/0xe00101 및 Unix 부착/REGISTER_FD와 구분한다. 이 default 경로만으로 기존 등록 링크·alias/held reference·지연 정리나 GPU 물리 반환이 없다고 추정하지 않는다.

## 숨기지 않는 예외

HOST_GET_CAPS_V2의 SOC 본문은 `sizeof(*params)`가 아니라 **`sizeof(params)`**, 즉 포인터 크기로 초기화한다. 현재 고정 Spark 모듈의 정적 disassembly에서도 `portMemSet` 길이8을 확인했다. 공개 params 구조체 크기3과 동일하다고 기록하지 않는다. 이번 관측은 실제 HAL 선택, backing buffer 크기, output 안전성이나 이 분기의 실제 실행을 증명하지 않는다. 해당 미확인은 Control에 명시적으로 남으며, GPU 이름에서 구현 variant를 추정하지 않는다. 공급자 kernel 코드를 변경하지 않았다.

class-list는 registry suppression 목록용 CPU 캐시를 처음 만들 수 있어 kernel-wide no-op이 아니다. channel-list는 각각의 handle을 기존 resource map에서 찾으며 invalid channel ID가 있어도 전체 성공이 가능하다. 조회 성공을 channel 유효성·완전한 목록·GPU 부재로 쓰지 않는다. 원문 payload를 새로 읽거나 결과 ID/캡을 합성하지 않는다.

## 실패·경쟁·재사용·재시작

원래 root/object generation이 없거나 이미 퇴역했거나 이후에 나타난 경우, 다른 class로 재사용됐거나 이전 opaque/정책 변경 구간과 겹치는 경우에는 기존 불확실성을 보존한다. duplicate client 참조는 원래 origin generation과 alias generation을 분리하여 각각 퇴역시킨다. 합성 Free·참조 퇴역 역시 물리 반환/독립 fence 권위가 아니다.

새 합성 Raw는 기존 client-context mode의 원문 COMMIT **전에만** 구성한다. 원래 actor/S1 COMMIT 뒤의 해석, 현재성·CAS·철회·fork·불확실한 commit·고정 decoder로도 재개할 수 없는 닫힌 Gap을 시험한다. 새 /tmp PG/API/archive에서 ACK 유실·키 없는 재시작·동시 중복·partial/revoked/reorder 및 비영 Credit hold/예약/quota 불변을 검증한다. DB35를 열거나 임의 SQL로 해제하지 않는다.

## 증거 수준

공개 archive SHA256 `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`의 수정하지 않은 SDK/header·generated dispatch·handler/callee·Unix wrapper26파일을 대조했다. header dependency11개, LOCAL 및 현재 Spark ARM64 C ABI 단언19개(class1/command6/sizeof6/offset6)를 검사했다. ARM64 시험은 stdin `cc -fsyntax-only`이며 새 GPU/BPF 실행이나 host 설정 변경이 아니다.

**새 실제 CUDA 수집이 아니라**, 봉인된 v0.811 실제 Raw를 새로운 파생 replay로 재해석했다. 원본 bytes/hash와 원래 Gap을 바꾸지 않았다. Core7→12는 새 Device call21/22/23과, 그 뒤 기존 root query call24/26이 다시 해석 가능한 데서 온다. 기존 native 생성 call28/29를 원래 순서에서 처리해 진단 참조가2→4(세대7/20/28/29)로 늘었다. 뒤늦게 숫자 handle을 채택한 것이 아니다. 퇴역 확정0·Free15 의무1/missing-object1·외부 수신자2·opaque/failed63·uncertain313은 유지한다.

실제 재생에서 나머지 Device 분류3개의 수용을 주장하지 않는다. 다음 미분류는 Subdevice class0x2080/call30/control0x20801303/payload1028이다. 실제 private ACK·관측 getter·Core 분류는 제품 source/S1·중앙 ACK·전체 FD/GPU allocation/end/fence·사용자 LWS 비영 정산을 대신하지 않는다.

Raw24frame/256528byte·41hook/66map/FD192 및 기존 전송 형식은 바뀌지 않는다. 최종 관련 회귀와 정적·offline build/호환·최대 wire·봉인 해시는 [검증 기록](../evidence/device-core-queries-2026-10-20.json)에 기록한다. 준비 실패/부분 성공은 최종 통과 수에 가산하지 않으며 전체 전수 수용은 남는다.

후속 조사용 원문62 command의 SDK/dispatch 색인도 공개 archive30파일의 bytes와 대조했다. 이는 후보 색인이지 추가 ABI/handler 수용이나 허용 목록이 아니다.

## 다음 필수 개발·시험

Subdevice0x20801303부터 이어지는 실제 호출들을 묶어 public ABI/handler·상태 변경 여부·GSP 경로·실패/경쟁/재시작을 검증한다. FD alias/held reference·실패 rollback/동시 등록/close·OS-event/map 수명 연결과 HOST HAL/output 미확인도 보존한다. 이후 같은 공식 설치의 source/S1/내구 Raw/headACK·원래 user cut/pidfd 종료 → 독립 전체 allocation/end/fence → 같은 사용자 LWS 비영 중앙 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수다. 선택 기능 확대 없이 **첫 팀 사용 배포판 미완료**다.
