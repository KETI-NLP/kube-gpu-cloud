# v0.640 — RM 정리 callback 실험과 실제 notrace 보호 사전검사

기준 `294f2f4` / DB schema062. [검증 증거](../evidence/rm-cleanup-probe-policy-v0640-2026-10-16.json).
P1-O3/R2의 구현·실제 반례다. **NVIDIA destructor·대상 allocation 물리 반환·GPU 실행·중앙 비영 정산은 아직 수용되지 않았다.**

## 구현과 영향 범위

`runtime_rm_cleanup_probe.py`는 기존 RM `_Session`으로 자기 metadata root 하나만 만들고 해제할 때
`clientDestruct_IMPL`의 진입·복귀를 확인하는 제한된 진단 구현이다. 임의 symbol/offset/PID/bytecode를
외부 입력으로 받지 않는다. root/boot/원래 main PID·TID/host PID namespace/정확한580.178.04를 검사한다.
모듈 BTF가 없으므로 private 구조체 offset·인자 register·kernel pointer를 읽거나 추측하지 않는다.

고정 BPF 프로그램 두 개와 array map 하나, 자기 스레드에 묶인 비상속 perf event 두 개만 사용한다.
array에는 진입·복귀·depth·순서 오류 계수만 남긴다. baseline0·진입1/복귀1/depth0/error0이 아니면 거절한다.
누락·중첩·재전달·다른 스레드 지연 정리는 timeout으로 성공 처리하지 않는다. return hook 먼저 설치하고
entry hook 먼저 끈다. 부분 생성/부착 실패·현재 권한 상실에도 원래 자기 FD를 모두 정리한다.
fork/thread 재채택·닫힌 trace 재시작·기존 device-enforcement BPF backend 확대·bpffs/tracefs 쓰기·상주 observer는 없다.

기존 승인 root/hostPID·RO host helper 및 현재 권한을 재검사한 동일 Spark 범위다. 새로운 CAP/RBAC/Pod/mount,
호스트 설정/파일·드라이버/OS/firmware 교체·GPU 계산 프로그램·DB/Unknown/원장 변경은 없다.
처음 실제 실험에는 자기 metadata root의 생성/해제가 있었으므로 “driver 무효과”로 표시하지 않는다.
임시 hook 생성 실패와 사용 후 close는 별도이며 사용자 자격·kernel 주소·verifier 원문은 출력하지 않는다.

## 실제 반례와 보정

같은 Spark boot `740756ad-e5bb-4547-8f43-85c3dba85604`, kernel7.0.0-1019-nvidia/driver580.178.04다.
기존 SYS_ADMIN/PERFMON/BPF 권한과 symbol이 있어도 NVIDIA core 함수의 perf 생성은 `EINVAL(22)`였다.
함수 이름의 module 접두사 유무·sample period0/1·자기 스레드/비활성 CPU0 비교도 이를 해소하지 않았다.
이 비교는 활성화·BPF 부착 없는 별도 단회 진단이며 자동 fallback/반복 재전송이 아니다.

대조군 `__arm64_sys_getpid`와 NVIDIA kernel wrapper `nvidia_close`는 disabled event 생성에 성공했고 즉시 닫았다.
반면 `clientDestruct_IMPL`, `rmclientDestruct_IMPL`, `serverFreeResourceTree`, `rm_cleanup_file_private`는 거절됐다.
공개 module 파일의 section/prologue와 실제 whitelist를 확인했다. core 함수 네 개는 ftrace 목록에 없고
대조군/wrapper는 있으며, 현재 커널은 DYNAMIC_FTRACE/KPROBE_EVENTS=y, KPROBE_EVENTS_ON_NOTRACE=n이다.
Linux [trace_kprobe의 notrace 검사](https://github.com/torvalds/linux/blob/master/kernel/trace/trace_kprobe.c)와
[Kconfig 보호 설명](https://github.com/torvalds/linux/blob/master/kernel/trace/Kconfig)은 이 조합의 거절을 설명한다.
추가 Kubernetes 권한 부족·노드 다운·GPU 고장으로 단정하지 않는다.

최종 구현의 `capabilities()`는 현재 root-owned 비쓰기 kernel config를 bounded read/SHA하고 ftrace 목록과
현재 신원을 재검사한다. 해당 보호에 걸리면 **GPU FD/root/map/program/event 생성 전에 거절**한다.
설정/목록 읽기 실패·중복·다른 module/변조도 허용으로 해석하지 않는다. eligibility=true조차 callback 수용은 아니다.
보호 설정 해제·다른 attach API/주소/offset으로 우회·비공식 드라이버 교체를 해결책으로 실행하지 않는다.

## 최신 소스 실제 대조 시험

별도 명시적 `control_probe()`는 자기 스레드의 고정 `getppid` 한 번만 관측한다. RM root/GPU FD를 만들지 않고
최신 동일 구현의 실제 BPF verifier·perf 부착/계수·정리를 검증한다. 실제 **진입1/복귀1/depth0/error0·own FD close**가 성공했다.
이는 kernel control 성공이지 NVIDIA callback 성공이 아니며, driver 진단의 fallback이 아니다.
같은 실제 실행에서 최종 NVIDIA preflight의 eligibility=false/notrace=true와 발행 전 거절도 확인했다.

최종7파일 **474 수집·474 실행·474 통과(신규85)**, collection/JUnit exact·JUnit24.792초·실패/오류/skip0다.
bytecode emulator·명시 TEST OS/driver 포트의 순서/누락/중첩·부분 FD 실패·현재성/권한·fork/thread·재시작·보호 정책과
기존 RM/ALL/원래 driver/physical source 경계·device-enforcement를 회귀했다. 합성 시험을 실제 driver 수용으로 합산하지 않는다.
예비41pass/1TEST 실패는 주입 지점10개에 TEST가11개를 기대한 오류였고 TEST만 보정했다. 예비65/68/85pass도 최종에 더하지 않는다.
전체 회귀 수집/실행은0이며 기존355pass를 이번 통과로 재표시하지 않는다.

후속 GET에서 Spark Ready/uncordoned·Rancher Ready4·원래 DB Pod UID/Ready와 volume6의 WS1/Spark RW각1 유지다.
desired3/actual2의 degraded는 남으며 HA/RPO/RTO 수용이 아니다. 이번 실제 DB/Unknown row 재조회·mutation은 없다.
source1599=기존1597 SHA 불변+새 구현/TEST2개다. SQL001..062·uv.lock·원본11·동결/native/역사 서명·민감 DB dump를 보존한다.
마지막 실제 제품 수용 source b401f05/image616은 그대로이며 새 개발 코드의 제품 배포는 하지 않았다.

## 다음 필수 개발·시험

**P1-O3/R2:** 이 core 함수 직접 probe 경로의 재시도/추가 OS 교체는 중단한다. 지원되는 OS allocator/worker·UVM 경계에서
원래 대상 RM root/자원과 지연 정리 완료를 전향적으로 연결할 수 있는지 정확한 driver source/ABI·현재 실제 관측으로 대조하고,
기존 kernel/pidfd/cgroup·완전 host FD/VMA와 결합하는 독립 release-source 계약/실패·경쟁·재시작 시험을 진행한다.
OS wrapper return·메모리 free·빈 PID/FD·일반 kernel control만으로 물리 반환을 발행하지 않는다.
관련 없는 모든 kernel client 부재·전역 framebuffer-free를 새 조건으로 추가하거나 구 Gap/Unknown180을 소급 해제하지 않는다.

이어서 실제 P1 사용자 GPU/NRI/raw/archive/headACK·재전송/current·적격 반환/기존 중앙 비영 정산·다중 노드 → 같은 설치
P2 offline/TLS/분리 DB 역할/API·CLI·worker/복구 → P3 운영/runbook/RC·고정 source 전체 회귀다. 첫 배포판은 미완료다.
