# v0.650 — 별도 프로세스의 target RM/UVM 생성·종료 실제 대조

기준 `1a359e6` / DB schema062. [증거](../evidence/target-cross-process-observation-v0650-2026-10-16.json).
P1-O3/R2 조사 중 target 생성 hook의 TID 배치만 보고 사용자 프로세스를 놓친다고 처음
판단했지만, kernel 소스·기존 실제 기록·새 교차 프로세스 시험으로 **그 판단을 정정했다**.
제품 코드/권한을 불필요하게 바꾸지 않았으며, 첫 배포판이나 whole-owner 복구 완료가 아니다.

## 확인된 동작과 불필요한 변경 배제

기존 `_UVMTrace`의 create event는 observer TID/-1 CPU, destroy/deferred event는
pid=-1/단일 CPU로 생성된다. 그러나 perf의 출력 대상 선택은 이 BPF의 target selector가 아니다.
[upstream Linux v7.0 kprobe/kretprobe dispatch](https://github.com/torvalds/linux/blob/v7.0/kernel/trace/trace_kprobe.c)
는 BPF 실행을 perf 출력 처리보다 먼저 한다. 실제 지원 host에서도 별도 PID의 생성·종료가
현재 배치로 관측됐다. NVIDIA Ubuntu kernel 전체가 upstream과 byte 동일하다는 주장은 아니다.
원래 cgroup ancestor·객체와 thread frame 선택은 기존 BPF가 수행한다.

따라서 “모든 create를 새 전역 hook으로 변경”, per-CPU 복제 attach, 새 상주 observer를
이번 해법으로 추가하지 않았다. source/서명/ACK를 물리 권위로 승격하지 않으며 기존
native/S1/current·ALL/end/fence/전체 host FD/VMA·원장/Credit 경로도 바꾸지 않았다.

별도로 [perf-link의 원래 perf file 참조](https://github.com/torvalds/linux/blob/v7.0/kernel/bpf/syscall.c)와
[bpffs의 link/map pin 경로](https://github.com/torvalds/linux/blob/v7.0/kernel/bpf/inode.c)를
확인했다. 이는 원래 kernel 관측 객체의 내구 수명 검토 근거이지 pin 성공·owner 상실 후
연속성·새 반환 권위의 증거가 아니다. 이번 pin/새 bpffs mount/상주 daemon 생성0이다.

## 실제 시험과 영향 범위

fresh GET에서 기존 cluster/product/system namespace UID·node 조회 권한·노드3 Ready/
보고된 GPU allocatable2와 Spark boot/kernel/driver를 대조했다. allocatable은 유휴 GPU나
반환의 증거가 아니다. Spark는 원래 node UID/boot `740756ad…`, kernel7.0.0-1019-nvidia,
GB10/driver580.178.04다. 기존 승인 `gpu-operator` helper의 UID·DaemonSet owner·image·
hostPID·read-only `/host`·exec 권한을 효과 직전에 다시 검사했다.

기존 실제 진단과 같은 seven-module payload SHA를 사용했다. 기존 권한·동일 함수10hook/
trace FD36개 안에서 자기 자식 프로세스 하나만 추가했다. 그 자식은 같은 helper cgroup을
유지하고 자기 affinity만 CPU19로 지정했다. 자기 `/dev/nvidiactl` RM root3개와 빈 UVM VA2개만
생성했다. GPU 등록·mmap·channel·memory allocation·계산·reset·다른 client 종료는 없다.

- observer PID1187827, actor TID1187833, child PID1187861로 서로 달랐다.
- child가 살아 있을 때 RM3/UVM2의 생성 진입·복귀가 관측됐고 destroy는 모두0이었다.
- 명시적 close 후 child exit0, RM3/UVM2 생성·종료 진입/복귀 일치·오류0·UVM retired2였다.
- 10hook 모두 kernel/BPF missed0, 같은 actor 유지·join, 자기 trace FD36개 EBADF를 확인했다.
- deferred entry/return은0이다. 실제 deferred 분기를 실행했다고 주장하지 않는다.

실제 사용자 member/grant·GPU 계산·원래 pilot S1/raw/archive/headACK·독립 물리 반환·중앙 비영
정산 수용은 아니다. 원래 owner/observer 상실을 실제 시험한 것도 아니다. 명시적 종료와 전체
관측 연속성, 빈 VA/RM class block과 GPU 전체 반환을 구분한다. 실제 GPU 사용량으로 합산0이다.

local wrapper의 불필요한 `decode` 오류는 helper exec 이전이었다. 이후 두 helper 예비는
launcher의 `main` 들여쓰기가 자식 코드 문자열에도 들어가 자식 compile 단계에서 거절됐다.
두 실패 원문을 보존하고 새 단회 시험에서 `dedent`만 보정했다. timeout 재전송/효과 Unknown
덮기/제품 검사 완화가 아니다. 최종 성공과 실패를 합산하지 않는다.

후속 GET에서 같은 Spark boot/uncordoned·Rancher Ready4·원래 DB Pod UID/Ready/WS1을
확인했다. Longhorn6은 각각 WS1/Spark RW각1이고 desired3/actual2의 degraded는 유지한다.
HA/RPO-RTO 수용은 아니며 replica/Pod/DB/OS/RBAC/권한/설치 변경0·35DB 접촉0이다.

## 자동 회귀·보존·다음

제품 소스 변경0. 기존 TEST UVM interpreter에 PID 인자(default41)를 추가하고 새 회귀24개를
작성했다. target 세 profile의 기존 perf 배치·다른 PID/원래 subtree·외부 subtree 거절·잘못된
프로세스의 return·deferred exact retirement와 독립 단일 PID 진단의 차이를 검사한다.
로컬 VM/syscall fixture는 kernel callback delivery 자체를 증명하지 않는다. 위 actual과 구분한다.

고정 source1619·관련5파일 **309 수집/실행/통과·신규24**·실패/오류/skip0·경고2·JUnit1.055초다.
collection/JUnit exact·전후 SHA 일치·기존1617 SHA 불변이며 변경된 기존 파일은 TEST helper1개다.
예비24pass는 최종에 합산0이다. 전체 프로젝트 수집/실행0·이번 실제 DB 접속/정산0이다.
설계 링크/원본 hash·OpenAPI·CRI proto·Ruff 검사/format·diff 공백·보호 경로 불변의 정적
검사7개도 통과했다. 경고2개는 기존 Starlette/httpx·anyio deprecation이다.
SQL001..062·uv.lock·원본11·동결/native·역사 signed raw·기존 민감 dump·Unknown180/oldGap을 보존한다.

다음 **P1-O3/R2:** 생성 hook 배치의 추측 수정을 반복하지 않고, 원래 capture의 kernel 객체
수명을 내구화해 fact commit 전 owner 상실에도 원래 Gap을 보존하는 적격 독립 반환/복구를
구현·검증한다. 기존 S1의 grant 전 intent/ready·현재 권한·원래 신원/누락·정리 경계를 유지한다.
동일 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current·target shared/export/
deferred/DMA·원래 end/fence/전체 host FD-VMA→기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·
중지/drain→같은 설치 P2 공식 사용자 여정/복구→P3 runbook/RC·고정 source 전수는 남는다.
마지막 수용 제품 source `b401f05373078344dc1640d1eb1176426221862b`/image0.616은 그대로이며
실제 배포 변경0이다. 첫 배포판은 미완료다.
