# v0.642 — 정확한 자기 RM root class block의 생성·해제 관측

기준 `a546816` / DB schema062. [검증 증거](../evidence/rm-root-class-lifecycle-v0642-2026-10-16.json).
P1-O3/R2의 실제 구성요소 진척이다. **전체 사용자 allocation·GPU 물리 반환/fence·실제 kernel deferred 분기·S1/중앙 정산 수용은 아니다.**

## 신원을 식별하는 근거

같은 Spark의 설치 module SHA, loaded GNU build-id와 srcversion, kernel/driver/boot를 고정한다.
공식 NVIDIA580.178.04 source와 해당 ELF의 아홉 함수 disassembly를 대조했다.
파일 상대 offset은 코드 검토 자료일 뿐이며 hook 주소/offset으로 사용하지 않는다.

`resservClientFactory`의 정상 `objCreate(RmClient)`는 default createFlags0으로
`__nvoc_handleObjCreateMemAlloc(sizeof(RmClient))`를 반드시 호출한다.
이 compiled build의 크기는624 bytes이며 nonpaged allocator→OS allocator에 크기·pointer를 그대로 전달한다.
해당 build에서는 fence/header를 더하거나 반환 pointer를 조정하지 않는다.
**성공한 자기 root 생성 구간 전체에서624-byte allocation이 정확히 하나여야 한다.**
성공한 root가 반드시 이 allocation을 사용한다는 source/build 근거와 유일성을 함께 요구한다.
크기만으로 root라 판단하거나 중복 중 첫 후보를 고르지 않는다. 다른 build에 이 크기를 일반화하지 않는다.

`__nvoc_objDelete`는 destructor를 호출한 뒤 non-inplace class block을 `portMemFree`로 해제한다.
`os_free_mem`의 정확한 동일 block 진입·복귀를 관측하므로 control FD close/Pod 부재/timeout을 해제로 간주하지 않는다.
다만 root class block 해제가 다른 RM client·export/share·GPU 작업의 모든 참조 소멸을 증명하지는 않는다.

## 구현과 실패 경계

새 agent `runtime_rm_root_lifecycle_probe.py`는 공개 `os_alloc_mem`/`os_free_mem` 경계만 사용한다.
지원되지 않는 protected core hook, notrace 우회, stack walking, private object offset 읽기는 없다.
공개 ARM64 인자와 성공한 output parameter8 bytes만 읽고 pointer는 private map 밖으로 내보내지 않는다.
생성은 자기 main PID/TID, 해제는 정확히 선택한 block으로 제한한다. 다른 thread/CPU의 해제도 연결한다.

기존 UVM의 owned-FD/perf-link/current/CPU/누락 검사를 공유하도록 고정 함수 이름·module·bytecode 생성 지점만 분리했다.
기존 RM/device enforcement backend의 syscall 권한은 넓히지 않는다.
네 hook마다 하나의 event/link만 만들며14개 자기 FD만 정리한다.
map의 atomic counters·별도 create/destroy thread-depth key는 중첩된 다른 호출의 return을 바깥 완료로 소비하지 않는다.
duplicate624·read/map 실패·depth 초과·pointer 재사용·누락·권한/CPU/build 변화는 거절한다.

GPU 등록/채널/메모리/계산 없는 자기 root 하나만 생성한다. 자기 control FD를 CPU19에 제한한 일회용 thread에서 닫는다.
원래 trace를 유지하면서 positive free 진입·복귀와 zero-miss coverage를 기다린다. timeout은 미입증이지 성공/재전송이 아니다.
협력 lock/custody는 close 전에 FD를 단회 소비한다. start 중단·늦은 worker·close 불확실성에도 FD 번호를 다시 닫거나 RM_FREE를 재시도하지 않는다.
종료한 trace/actor를 새 실행으로 재채택하지 않는다.

## 실제 최종 결과와 영향

최종 동일 소스의 Spark580/kernel7.0-1019 새 실험은 **생성1/1·free1/1·오류0**이다.
anchor CPU0/close CPU19,20 online CPUs, 다른 thread에서 정확한 block 해제,
네 link의 kernel probe/BPF recursion missed0와 own trace FD 정리를 확인했다.
기존 UVM도 변경된 동일 backend로 별도 실제 회귀해 create1/1·destroy1/1·오류/누락0·FD 정리를 확인했다.
첫 root 실험 성공은 추가 최종 상태 검사/CPU 결과 필드 보강 전 소스이므로 별도 보존하고 최종 수용에 대체하지 않는다.

기존 승인된 root/hostPID·RO helper·현재 권한과 자기 일회용 thread affinity 범위다.
새 CAP/RBAC/Pod/mount/host 파일·상주 observer·제품 배포·driver 변경은 없다.
RM root 생성/종료라는 driver 효과는 있으며 무효과라고 표현하지 않는다.
다른 client 종료·GPU reset/연산·DB 연결/회계/Unknown 변경은 없다.
후속 GET에서 Rancher Ready4·원래 DB Pod Ready/WS1·volume6 모두 WS1/Spark RW각1 유지다.
desired3/actual2의 degraded는 남으며 HA/RPO/RTO 수용으로 확대하지 않는다.

## 로컬 시험과 남은 수용

안정화한 source1603의 관련9파일 **640 수집·640 실행·640 통과(신규88)**,
collection/JUnit exact·JUnit25.535초·경고2·실패/오류/skip0이다. 전체 회귀 수집/실행0이다.
기존1601 source 중 UVM backend1개만 의도적으로 보정하고 나머지1600 SHA는 불변이다.
SQL001..062·uv.lock·원본11·동결/native/서명 이력·민감 dump·보존35DB는 보존했다.

bytecode emulator와 명시 TEST OS/link/driver는 root 유일성·다른 thread·중첩·누락/용량/read 실패,
부분 setup/정리·권한 상실·build/inode 변화·기동 중단·늦은 worker·timeout·single-use 재시작 거절을 검증한다.
이 fixture 양성은 실제 kernel deferred branch·물리 권위가 아니다.
첫 sandbox 실행은638pass/2setup error였다. `/usr` owner가 nobody로 매핑돼 기존 custody 검사가 정확히 거절했다.
실제 host의 root 소유권에서 동일640개를 재실행해 수용했으며 검사/기존 fixture를 완화하지 않았다.
예비/분리 실행·진단 runner 오류는 최종 통과 수에 합산하지 않는다.

다음 **P1-O3/R2**는 원래 사용자 실행의 RM root들과 UVM 전체 target 범위를 생성 때부터 포착해
기존 original owner/GPUMap·signed S1·kernel/pidfd/cgroup·전체 host FD/VMA에 연결하는 것이다.
자기 root 하나의 성공을 전체 반환으로 승격하지 않고 shared/export·지연 정리와 실패/경쟁/재시작을 검증한다.
그 뒤 실제 P1 GPU/NRI/raw/archive/headACK/current·적격 반환·기존 비영 정산/다중 노드,
같은 설치 P2 공식 API/CLI/worker·offline/TLS/분리 역할/복구,
P3 runbook/RC·고정 source 전수를 완료한다. oldGap/Unknown180·예약·Credit·slot을 소급 해제하지 않는다.
