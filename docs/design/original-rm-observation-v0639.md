# v0.639 — 원래 owner의 RM 관측·내구 S1·동시 조회 경합 보정

기준 `3b1ee3a` / DB schema062. [검증 증거](../evidence/original-rm-observation-v0639-2026-10-16.json).
P1-O3/R2의 필요한 중간 구현이며 **적격 독립 반환·사용자 GPU·중앙 비영 정산·첫 배포판 완료는 아니다**. 이번 실제 증거는 기존 승인 helper의 RM component 조회이고, 원래 owner/S1 결합은 로컬 시험이다. 두 증거 수준을 합쳐 실제 사용자 LWS 수용이라고 표시하지 않는다.

## 실제 반례로 제한한 관측 범위

NVIDIA 공식 [580.178.04 handler](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/gpu/subdevice/subdevice_ctrl_gpu_kernel.c)의 `subdeviceCtrlCmdGpuGetPids_IMPL`는 Subdevice class만 Subdevice iterator로 연결한다. Device class를 넣으면 내부 helper에 있는 Device 분기로 연결되는 것이 아니라 ChannelDescendant 검색으로 간다. helper에 분기가 있다는 사실만으로 공개 제어 API의 지원을 주장할 수 없다.

현재 boot/같은 helper·정상 GPU FD에서 Device class 인수의 별도 실제 진단이 목록 경계/자기 PID 검사에서 거절됐다. 원시 count를 출력하지 않았으므로 정확한 count 관측을 주장하지 않는다. 공개 handler 구현은 이 거절을 설명하며, 이 호출을 완전 목록·빈 GPU·반환으로 해석하지 않는다. 해당 인수/source bytes·intent/terminal을 private에 보존했다. 자동 fallback 또는 같은 세션 재전송은 없다.

검토 후 **명시적으로 지원되는 Subdevice profile의 새 진단**은 `2026-10-15T20:58:43Z`에 성공했다. driver580.178.04·GPU UUID/newboot 일치, user client7개/비영 memory row3개·own metadata session 정리다. 원문은 private0600에만 보존했다. 후속 GET에서 Spark Ready/uncordoned·Rancher4·원래 DB UID/Ready·volume6의 WS1/Spark RW각1을 확인했다. 목표3/실제2의 degraded는 남는다. 새 CAP/RBAC/mount/host 파일/상주 observer·GPU 프로그램·DB/원장 변경은 없다.

Subdevice 관측은 internal/kernel client·Device-only 자원을 포함하는 전역 완전성 증거가 아니다. 실제 반례 이후 이를 physical/v2로 승격하는 미배포 실험을 폐기했다. 합성 fixture의 긍정 결과로 실제 지원을 정의하지 않았다. 프로토타입 TEST/source는 private에 보존했고 제품의 기존 physical 계약·원장·Credit을 변경하지 않았다.

같은 공식 source의 `nvidia_close`와 `rm_cleanup_file_private`/`_deferredClientListFreeCallback`에는 조건부 지연 정리/worker 경로가 있다. 이는 이 노드에서 지금 미정리 work가 있다는 관측이나 당시 API 실패 원인 증명이 아니다. 다만 FD 소실·제어 API의 성공·짧은 timeout만으로 실제 자원 정리 완료를 단정할 수 없다는 근거다. 다음 검증은 전역 GPU 무활동을 새로 강제하는 것이 아니라 원래 대상 allocation의 이 수명을 닫는 긍정 증거에 집중한다.

## 공유 구현과 원래 신원

v638의 stdlib ctypes 구현을 agent package의 `runtime_rm_client_probe.py` 한 곳으로 옮겼다. 기존 script는 그 구현의 얇은 진단 entrypoint다. ABI 크기/정렬, 정상 root/장치 접근, driver/newboot/PID namespace, 자기 metadata 정리, 포화·MIG·PID churn/birth·불명 memory 거절은 유지한다. 새로운 API/회계기나 이중 드라이버 구현은 만들지 않았다.

`OriginalGPUDriverInventory`는 명시적 RM 진단 선언만 별도로 받아 원래 creator·GPUMap·host admission·infrastructure에 묶는다. installed source의 root ownership/비쓰기 mode·bounded SHA·held inode/경로·구현 함수들을 고정하고, 같은 owner slot을 latch한다. 각 조회의 전후 현재성/권한·원래 device node/namespace를 검사한다. 질의 중 자기 GPU FD가 필요한 동안에는 placement/permission을 검사하고, 전후에 기존 SELF FD/VMA idle 검사를 수행한다. 실패 후 모호한 metadata session은 latch하여 자동 재연결하지 않는다. close는 claim/예약 반환이 아니다.

32개 경쟁 시험에서 기존 `quiescent`의 inventory 반환 후 잠금 해제 구간이 다른 조회의 GPU metadata FD와 겹칠 수 있음을 확인했다. 이제 `current`와 전체 `quiescent`를 같은 creator metadata RLock으로 직렬화하고, fork는 잠금 전에 원래 PID로 거절한다. 이는 기존 NVML 경로에도 적용되는 경합 보정이며 FD/VMA 검사를 생략하지 않는다.

## 기존 S1에 남기는 제한된 원문

provider-only `retain_observation(node)`는 incoming raw/time/path/positive callback을 받지 않는다. 원래 GPUNode·allocation issuer/claim·GPUMap/owner·target·현재 실행 권한을 같은 owner→runtime lease 순서로 검사하고 실제 driver inventory를 읽는다. 현재성을 재검사한 후 기존 signed S1에 `GPUDriverObservation`을 append한다. 별도 저장소·observer key·DB schema·계량/회계는 없다.

replay는 closed profile/ABI·source SHA·cluster/node/boot·observer creator·GPU/target과 원래 Open을 대조한다. 내용 digest가 같은 관측은 멱등 보존하고, 중복 record ID를 다시 append하는 replay는 거절한다. 같은 내용의 옛 행은 옛 원문일 뿐 새 currentness/head/ACK가 아니다. 다른 관측은 새 행이며 기존 행을 고치지 않는다. 기록이 없는 역사 journal의 replay shape는 그대로다. 응답 유실 후 이미 커밋된 S1은 driver가 닫혀도 읽을 수 있으나 새 관측·fresh 권위로 재해석하지 않는다.

모든 observation 및 S1 envelope의 execution/release/settlement/accounting 플래그는 false다. 이 원문은 release outbox의 적격 fact가 아니며, 이번에는 중앙 archive/headACK 전송이나 원래 실행의 실제 S1 수용을 주장하지 않는다. 기존 NRI·usage/release 경로도 재작성하지 않았다.

## 완전성·실행 경계 유지

RM inventory는 기존 ALL inventory parser에서 거절된다. 특히 바깥 profile/mode만 ALL/v1로 바꾸고 RM 선언을 끼워 넣는 laundering도 거절한다. 기존 ALL inventory 안의 선언 검사는 이제 `physical_declaration`으로 구분하여, 일반 진단 선언의 형식 확장을 반환 권위 확장으로 오인하지 않는다.

RM의 `quiescent`는 새 GPU I/O 이전에 거절한다. 공식 release execution 입력·첫 native preflight·원래 release-source factory도 RM 진단 선언으로 활성화할 수 없다. 기존 physical fact/independent source/claim CAS·중앙 usage/원장/Credit 계약은 그대로다. 따라서 0 memory 또는 적격 kernel metadata와 결합한 합성 fixture만으로 `all_allocations_enumerated=true`를 발행하지 않는다. 이 미충족 조건을 완료에서 빼거나 새 프로젝트/예산으로 Unknown을 우회하지 않는다.

## 시험·보존

최종 관련10파일 **355 수집·355 실행·355 통과, 신규61**, 경고3·실패/오류/skip0·collection/JUnit exact·JUnit524.037초다. ioctl emulator/명시 TEST root·kernel 포트와 실제 로컬 source FD·RLock·signed S1을 구분한다. 경쟁/권한/함수·inode drift/부분·포화·MIG·PID 변경/멱등·응답 유실/닫힌 driver replay/버전 laundering·실행 거절과 기존 physical/claim CAS/startup/journal을 회귀했다. DB 시험은 새 `/tmp` PostgreSQL만 사용했다. 경고는 기존 FastAPI/Starlette 두 개와 기존 다중 thread 이후 fork 시험의 Python 경고 한 개이며 억제하지 않았다.

예비 실행은 최종 합산하지 않는다. TEST source의 개발자 쓰기 mode/경로를 실제 root 설치물로 오인하지 않도록 private0644 copy와 명시 TEST metadata 포트를 사용했고, TEST close 순서 기대를 집합 대조로 수정했다. 동시조회 idle 경합과 S1의 일반 append가 자동 content-dedup하지 않는 점은 제품 코드에서 보정했다. 미배포 physical 승격 실험의23pass/1fail은 폐기한 설계의 로컬 결과이며, 그 API 실패의 원인 확정이나 실제 권위 수용으로 쓰지 않는다. 해당 fixture는 공개 handler의 Device class 지원 여부를 보장하지 못했으므로 양성 시험만으로 실제 호환성을 주장하지 않았다. 이후 보존한 최종 설계는 승격 자체를 거절한다.

source1597=기존1593 중 명시9파일 보정+새4파일이다. 나머지1584 SHA·SQL001..062·uv.lock·원본11·동결/native/서명/과거 증거·기존 DB dump를 보존한다. 보존35DB를 건드리거나 실제 DB/기존 Unknown180/예약/exposure block을 변경·해제하지 않았다. 이번 Unknown row의 별도 실제 DB 재조회는 하지 않았다. 마지막 실제 제품 수용은 source b401f05/image616이며 이 개발 소스와 구별한다. 이번 전체 회귀 수집/실행은0이다.

## 다음 필수 개발·시험

**P1-O3/R2:** 지원580에서 **대상 allocation 범위**의 Device-only 자원·지연 정리가 누락되지 않는 적격 독립 반환 경로를 구현·검증해야 한다. 우선 기존 원래 kernel/pidfd/cgroup·완전 host FD/VMA와 vendor client 정리 경로가 이 범위를 닫는지 대조하고, 그 조합의 명시적 계약·실제 수용으로 진행한다. 관련 없는 모든 kernel/internal client의 부재나 전역 framebuffer-free를 새 완료 조건으로 강제하지 않는다. 공개 API의 class mapping·driver 원문/실제 동작을 확인하며 이름만 바꾼 부분 목록이나 합성 양성으로 gate를 통과시키지 않는다. 독립 source와 새boot 신원 검증은 전향적으로만 수행하고 기존 Gap/Unknown을 소급 해소하지 않는다.

이어 실제 P1 사용자 LWS GPU/NRI/raw/archive/headACK/재전송/current/적격 반환·기존 중앙 비영 usage/원장/Credit·다중 노드 학습/추론 → 동일 설치 P2 offline/TLS/분리 역할/API·CLI·worker·복구 → P3 지원 범위/runbook/RC·고정 source 전수다. UI·선택 HA/새 GPU 필수화로 초판 범위를 확대하지 않으며 첫 배포판 목표는 그대로 미완료다.
