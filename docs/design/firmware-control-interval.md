# 원래 BinaryApi 호출과 GSP 구간 관측 — v0.814

v0.815의 실제 후속은 별도 [공개 control-prefix 복사 모드](original-control-copy-prefix.md)다.
아래 RPC entrypoint 모드의 실제 미수용·errno22는 그대로이며, 새로운 성공으로 소급하지 않는다.

## 목적과 수용 경계

v0.813의 다음 미분류는 원래 call34, class `0x2081`, command
`0x20810108`, 외부 payload 992byte다. 이 증분은 이 호출을 조회로
허용하는 작업이 아니다. 명시적인 진단 모드에서 원래 native/task/arg-copy와
GSP 함수 진입·반환을 연결하는 로컬 구현 및 실패 경계를 검증한다.
기존 중앙 usage/release·원장·Credit 경로는 변경하지 않는다.

**현재 Spark에서는 이 모드의 실제 수집을 수용하지 않았다.**
같은 승인 노드·boot·580.178.04 모듈에서 `rpcRmApiControl_GSP`가
`available_filter_functions`에 없었다(정확한 항목0). 이는 현재 loader의
사전조건 실패이며, **커널의 kprobe 금지나 권한 부족을 확정하는 결과는 아니다.**
[Linux ftrace 문서](https://docs.kernel.org/trace/ftrace.html)의 함수 목록과
[kprobe 금지 목록](https://www.kernel.org/doc/html/latest/trace/kprobetrace.html)은
구분한다. 더 높은 권한이나 내부 offset 우회로 해결하지 않는다.
설치 전 정확한 모듈 이름·중복·현재성을
검사하여 거절하며, 기존 모드로 자동 fallback하지 않는다.

추가 실제 검사에서 이 함수는 정확한 module text symbol로 존재하고, 읽은
kprobe blacklist768개 주소 범위 밖이었다. 그러나 자기 PID에 대한 **비활성
entry perf event 등록은 errno22로 거절**됐다. 같은 인자·동일 모듈의 공개
`os_mem_copy` 비교 검사는 entry/return 모두 성공했다. 각 FD를 즉시 닫았고,
enable·BPF 부착·GPU 실행은0이다. 이름 목록이나 범위 밖이라는 사실만으로
등록 성공을 추정하지 않는다. 이 결과는 시험한 자기 PID·비활성 PMU 방식의
RPC 등록 거절이지, 노드 offline·RBAC 부족·모든 관측 방식의 불가능성을 확정하거나
커널 거절 우회를 정당화하는 증거가 아니다.

## 공개 소스에서 확인한 것과 확인하지 못한 것

보존된 NVIDIA 580.178.04 archive의 `binary_api.c`, `rpc_common.c`,
`vgpu/rpc.c`, `g_kernel_gsp_nvoc.h`, class2081 및 FINN header를 대조했다.
BinaryApi는 조건에 따라 virtual/physical RMAPI로 전달하지만, command 번호와
성공 status만으로 조회·무효과를 선언할 공개 payload 계약은 확인하지 못했다.

`rpcRmApiControl_GSP(RM_API*, client, object, command, params, size)`는
CPU 캐시, serialization, 메시지 복사·전송, 응답·copyout 경로를 가진다.
따라서 함수 진입/반환 성공조차 실제 send/reply·GPU 효과 완료 증거가 아니다.
인자 scalars 일치와 pointer **존재**는 payload 동일성도 아니다.
LOCAL 및 같은 Spark ARM64의 C ABI5 단언은 함수/외부 header 형식 검증이며,
불투명한 992byte payload ABI 검증이 아니다.

## 구현 계약

- 명시 profile `runtime-original-rm-firmware-control-1024/v1`, mode
  `rm-native-task-firmware-control-1024`. 제품 기본값·source 등록은 변경하지 않는다.
- 기존 original native 1024slot, task/start/cgroup/epoch, private arg-copy,
  client-context active128byte에 결속한다. post-hoc TID/handle/time join이나
  늦은 객체 채택은 하지 않는다.
- 정확한 NVOS54 header/command/size/flags만 descriptor tag6으로 선택한다.
  원래 worker에 대한 private32byte HASH에 native ordinal·arg-copy·중첩 depth·
  선택 depth를 보존한다. unrelated 내부 호출의 반환을 선택 호출 반환으로 오인하지 않는다.
- 선택 진입·반환 phase는 CAS로 0→1→3, 원래 native 종료 publication은 기존
  phase2다. 누락된 반환·중복 선택·재진입·잘못된 원래 slot·task 재사용·CAS 경쟁·
  map 실패·현재성 손실은 기존 sticky Gap을 유지한다. 선택 함수 미관측은
  '없음'이 아니라 '미관측'이다.
- payload/user memory를 읽지 않는다. 커널 주소·FD 숫자는 Raw로 내보내지 않는다.
  Raw descriptor에는 존재 bit, u32 반환 status, phase/tag만 남긴다.
- 기존 actor/S1 **원문 COMMIT 후** 해석한다. 기존 opaque/poisoned 구간과
  unclassified-control을 지우지 않으며, Core query·reference retirement로 승격하지 않는다.
- 기존 archive/headACK·멱등 재전송·철회/CAS·불변 Gap·원자 회계/감사 계약을 재사용한다.
  로컬 시험의 Credit/예약/quota는 비영 상태로 불변을 확인한다.

합성 구현상 추가2hook/2map, map-value2112byte(커널 overhead 제외),
전체43hook/68map/FD200를 예상한다. **이것은 실제 load 결과가 아니다.**
Raw는 기존24frame/256528byte이며, 추가 link/currentness/miss 검증이 필요하다.
모든 physical/accounting/handler/payload/firmware-completion 권위는 false다.

## 공개 복사 경로로 이어갈 작업

보호/미지원 함수 대신 기존 `os_mem_copy`와 검증된 GSP send/receive
callsite를 사용하는 경로를 조사했다. 공개 `rpc_gsp_rm_control_v03_00`의 고정
header는40byte이며, queue48 + RPC32 + control40은 **120byte**다.
기존 Free/Alloc copy의 최대112byte를 그대로 읽어 놓고 전체 control header를
검증했다고 주장해서는 안 된다. serialization 후 size도 원래992와 다를 수 있다.

실제 module의 symbol·blacklist·등록 비교까지 확인했으므로 RPC 지점은 재시도나
내부 offset 우회하지 않는다. 다음 증분은 등록 가능한 공개 복사 경계와
원래 호출·queue incarnation을 결속하고,
고정 prefix120byte, continuation/CC/serialization/예약 필드·실패·중첩·현재성·
wire 한도를 실제 소스와 대조하여 구현한다. 기존 원문은 새 mode로 재표기하지 않는다.
send/receive 복사만으로 firmware handler 의미나 전체 GPU 반환을 수용하지 않는다.
별도의 allocation/end/fence 및 같은 사용자 LWS 비영 중앙 정산 수용은 계속 필요하다.

## 검증 기록

[증거](../evidence/firmware-control-interval-2026-10-20.json)에 snapshot별
수집/실행/통과, 준비 실패, 보존 해시, LOCAL/실제 읽기 전용 결과를 분리한다.
이 문서의 모드는 연구 진단 계약이며 P1 완료·제품 rollout·실제 GPU 수용을 뜻하지 않는다.
