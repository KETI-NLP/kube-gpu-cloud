# v0.638 — Spark 580용 RM 사용자 client 관측 후보

기준 `ee87e8e` / DB schema062. [검증 증거](../evidence/spark-rm-client-probe-v0638-2026-10-16.json).
이번 증분은 공식 Spark OS 업데이트 후 남은 NVML ALL 호환성 문제를 위한 **명시적 별도 진단 profile**이다. 기존 ALL inventory를 대체·완화하거나 물리 반환 권위를 새로 만들지 않는다.

## 계약과 구현

공식 NVIDIA [580.178.04 소스](https://github.com/NVIDIA/open-gpu-kernel-modules/tree/580.178.04)의 [RM 제어 ABI](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/common/sdk/nvidia/inc/ctrl/ctrl2080/ctrl2080gpu.h)와 [구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/gpu/gpu_rmapi.c)을 대조했다. `GPU_GET_PIDS`의 class=Subdevice는 GPU context가 없는 사용자 client까지 조회하지만 **internal/kernel client는 제외**한다. 따라서 이를 전역 GPU 무활동·물리 반환 증거라고 부를 수 없다. compute/graphics/MPS 목록을 합쳐 ALL로 표시하는 방식도 쓰지 않는다.

`scripts/runtime_rm_client_probe.py`는 stdlib 기반의 독립 후보이며 자동 실행·자동 fallback이 없다. profile은 `gpu-platform-rm-user-client-probe/v1`, 지원 범위는 exact driver580.178.04·64-bit ABI·단일 비분할 GPU·초기 PID namespace·root의 정상 장치 접근이다. 기존 node UID/boot/helper/실행 권한은 caller가 현재 읽고, 함수 안에서는 같은 PID/thread·boot·loaded driver·현재 callback을 각 RM 호출 전후 재검사한다. cached bool/dict 반환은 거절한다.

자기 root/device/subdevice metadata handle만 생성하고 closed GET whitelist만 사용한다. Device는 explicit-only VA mode이며 application VASpace·memory·channel 할당, setter/reset, 다른 client 해제는 없다. metadata handle의 driver 내부 관리 효과까지 없다고 주장하지 않는다. 성공·실패 모두 같은 own root 및 FD를 닫고, 정리 실패는 성공으로 반환하지 않는다. 소유권이 없는 다른 세션의 복구·재채택·자동 재전송 경로는 없다.

조회는 다음 조건에서 거절한다.

- GPU UUID/단일 device·subdevice·instance가 다르거나 root/device FD 신원이 달라짐.
- MIG/SMC mode가 enabled/pending/unknown이거나 API 오류. positive unsupported/disabled 값만 허용.
- PID 목록의 중복·0·자기 관찰 PID 누락·950개 table 포화. vendor 구현은 포화에서 성공을 돌려주므로 명시적으로 거절.
- 200개 이하 batch의 per-PID 오류·unavailable memory·GPU/compute instance 불일치.
- 조회 전후 PID 집합·`/proc/<pid>/stat` birth ticks 변화 또는 읽기 실패.

목록과 birth의 양쪽 일치는 해당 진단 구간 검사이지 이후 실행 차단 보장이 아니다. memory 여섯 필드는 관측 원문이며 별도 사용량/원장/Credit으로 전환하지 않는다. 결과의 `internal_kernel_clients_included`와 `physical_or_execution_or_accounting_authority`는 항상 false다. 기존 physical inventory validator가 이 결과를 거절하는 시험을 포함했다.

## 실제 Spark에서 확인한 것

기존 승인된 root/hostPID·read-only `/host` helper의 현재 Pod/owner UID·image/Ready·node UID/newboot·cluster 신원·exec 권한을 확인했다. 새 CAP/RBAC·mount·host 파일·상주 observer를 만들지 않았다. 원문·PID·birth는 private `/tmp/gp638.TKbNdDLO`에만 보존하고 commit하지 않는다. 기존 LAUNCHER로 메모리 내 pinned source를 실행했으며 제품 재배포는 아니다.

실제 진단 중 Device metadata 할당의 insufficient permission을 확인했다. [vendor의 정상 GPU 접근 검사](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv.c)는 root UID뿐 아니라 해당 GPU FD가 현재 열려 있음을 요구한다. `/dev/nvidia0`을 정상 권한으로 열고 major/minor와 UUID를 대조했다. 권한 우회나 cgroup 정책 변경은 없다. 이어 partition API의 NOT_SUPPORTED는 비분할로 간주하지 않고, positive SMC mode 조회로 바꾸었다. 실패한 세 관측의 intent/terminal도 남겼으며 재전송·같은 세션 복구로 취급하지 않았다.

최종 같은 boot `740756ad-e5bb-4547-8f43-85c3dba85604` / driver580.178.04 / GB10 UUID 일치에서 **사용자 client7개, 그중 비영 memory row3개**를 읽고 own metadata session 정리 성공을 확인했다. 이는 빈 GPU 증거가 아니다. 로컬과 실제 ARM64 compiler에서 같은 공식 헤더 전처리 bytes의 **ABI static assertion24개씩**을 통과했으며 실행 파일/host 파일을 생성하지 않았다. 이 C 확인을 pytest 통과 수로 합산하지 않는다.

후속 GET `2026-10-15T20:34:12Z`에서 Spark Ready/uncordoned·Rancher Ready4·원래 DB UID/Ready·Longhorn volume6의 WS1/Spark RW각1을 확인했다. 목표3/실제2의 degraded는 유지되며 HA/완전 데이터 대조/RPO-RTO 수용은 아니다. old Gap/source epoch·Unknown180·active 예약·exposure block을 바꾸지 않았다. 마지막 실제 제품은 source b401f05/image616으로 개발 후보와 구별한다.

## 시험과 실패 기록

관련4파일 **140 수집·140 실행·140 통과, 신규40**, 경고3·실패/오류/skip0·collection/JUnit node ID exact·JUnit270.538초다. 신규40개는 ioctl emulator·실제 로컬 `/dev/null` FD를 쓰며 GPU/authority fixture가 아니다. 실패·PID churn/reuse·current loss·cleanup·두 새 관측의 세션 비재사용·setter/새 할당 class 거절을 검증하고 기존 NVML/physical-fact/mTLS·회계 경계를 회귀한다. DB를 쓰는 시험은 새 `/tmp` PostgreSQL fixture만 사용했다. 경고는 기존 FastAPI/Starlette 두 개와 기존 다중 thread 이후 fork 시험의 Python 경고 한 개이며 새 경고 억제는 없다.

초기 관련 실행 두 번은 각각102pass/38setup error였고 최종 통과에 더하지 않는다. 이후 분리한 기존 physical-fact 파일은38pass였으나 이 역시 최종 중복 합산하지 않는다. 순서 문제를 의심해 예외 context를 확인한 결과 private runner의 `umask077` 상속이 원인이었다. 기존 rootfs fixture는 mkdir0755와 OCI0755를 비교하지만 실제 생성0700으로 거절됐다. **기존 fixture만으로077 실패/022 성공**을 재현했다. 시험 자식에 표준022를 명시하고 private 상위 디렉터리0700/기록0600을 유지했다. 보안 검사·기존 제품/fixture를 완화하지 않았다. 조사용102pass/1setup error, 예비 신규 시험 실행도 최종 합산하지 않는다.

고정 source1593=기존1591 전체 SHA 불변+새 script/TEST2개다. SQL001..062·uv.lock·원본11·동결/native/서명/과거 증거·기존 DB dump를 보존한다. 전체 회귀 수집/실행은 이번0이며 과거 전수 수집을 통과로 표시하지 않는다.

## 다음 필수 개발·시험

**P1-O3/R2:** 이 별도 profile의 명시적 의미·원문/ABI 신원과 retained-original kernel/current·기존 독립 release source 경로를 계약으로 연결한다. 기존 ALL/v1 성공을 위조하지 않고 미지원·포화·PID churn·owner loss·응답 유실/재시작을 시험한다. 새boot source 등록은 전향적으로만 수행하며 과거 Gap/Unknown을 소급 해소하지 않는다. 아직 해당 통합·적격 독립 반환 권위는 완성되지 않았다.

이어 실제 사용자 LWS GPU/NRI/raw/archive/headACK/재전송/current/적격 반환·기존 중앙 비영 usage/원장/Credit·멀티노드 → 동일 설치 P2 offline/TLS/분리 DB 역할/API·CLI·worker/복구 → P3 runbook/RC·고정 source 전수다. 추가 OS/driver 강제 교체·H200/새 클러스터 필수화·선택 기능·중복 회계기는 추가하지 않는다. 첫 배포판은 미완료다.
