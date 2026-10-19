# v0.781 — 원래 host census의 task별 FD/VMA 읽기 일관성

P1-O3/R2-A의 [사용자/source 참조 전달](native-process-provenance-delivery.md) 다음으로, 기존 admission·allocator End·observer idle의 host FD/VMA 읽기를 보강한다. 새 observer·hook·권한·source/key/journal/표·회계기나 physical backend를 추가하지 않는다. 기존 중앙 usage/release·원장·Credit, 원래 host namespace/creator/claim·root/member deny·anchor pidfd·현재 권한·CAS·불변 이력 경계를 재사용한다.

## 구현과 비용

`runtime_gpu_mappings.device_descriptors`는 `/proc/PID/task/TID/fd`를 두 번 읽어 번호 집합과 각 항목의 `st_dev/st_ino/st_mode/st_rdev`가 같은지 확인한다. self도 `scandir`의 열거 FD가 살아 있는 동안 stat하므로, 열거기가 만든 방금 닫힌 FD를 건너뛰는 예외가 필요하지 않다. 이름·타입·중복·한도를 검증하고, 열거한 FD의 stat 실패는 기존 `GPUDeviceMappingsError`로 닫는다. 바깥 task-exit 예외가 이것을 빈 task 관측으로 바꾸지 못한다. 실제 FD가 **열거 전에** 이미 닫혀 이름이 없는 상태와, 열거 후 사라져 읽지 못한 상태를 구분한다.

`device_mappings`도 이름 집합만 비교하던 방식을 두 번의 전체 backing 메타데이터 비교로 보강했다. 같은 주소 범위가 unmap/remap되어 이름은 그대로인데 inode·device·mode·rdev가 달라지는 경쟁을 거절한다. 경로 표시명이나 `/proc/maps`의 파일시스템 device 번호를 GPU rdev로 해석하지 않는다.

두 helper를 기존 `OriginalGPUKernelCustody._foreign_fds`, allocator `census`, `observer_idle`에 연결한다. 모든 thread의 개별 FD table/cgroup·원래 TID birth 전후 검사·전체 host/member/권한 재검사는 그대로다. 기존 65,536 task·1,048,576 FD/VMA entry 한도를 올리지 않는다. 반환 count는 한 관측의 항목 수이며 실제 metadata 읽기는 최대 두 sweep이다. 두 snapshot을 비교하는 동안 task별 메모리와 읽기 비용이 늘어난다. 새 상시 daemon·프로세스 정지·host 설정 변경·재시도 loop/timeout 사실은 없다. 불안정한 읽기는 이 관측의 실패이지 Unknown/claim 해제나 자동 rearm 조건이 아니다.

## 실제 로컬 시험이 증명한 것과 증명하지 않은 것

실제 로컬 `/dev/null`·`/dev/zero`와 자체 자식에서 dup 뒤 원본 close, fork 상속 뒤 부모 FD close, 동일 FD 번호의 다른 device 재사용·두 읽기 사이 close를 검증한다. 고정 C `clone` fixture는 같은 TGID의 nonleader thread를 `CLONE_FILES` 유무로 만들고, 부모의 `/dev/null`과 thread의 `/dev/zero`가 공유 table에서는 함께 바뀌고 개별 table에서는 다르게 보임을 확인한다. 새 커널 capability·GPU/클러스터 접근 없이 수행한 OS 수명 시험이다.

실제 SCM_RIGHTS 시험에서는 sender FD를 닫은 뒤 task FD 목록이 비어도 **소켓 대기열이 참조를 보유하고, 이후 recvmsg에서 살아 있는 FD가 나온다**. 따라서 이 helper의 빈 결과는 전체 참조 종료·FD export 차단·GPU 물리 반환이 아니다. 동일 inode/rdev는 동일 open-file-description의 birth/세대를 증명하지 않는다. 두 snapshot 사이의 ABA·모든 fork/dup/위임/queue 수명을 모두 관측했다는 주장도 하지 않는다. 기존 사용자 seccomp의 FD-export 제한을 이 TEST로 확대하거나 해제하지 않는다.

FD/VMA 메타데이터 교체·누락·오류·한도·위조 rdev 양성은 별도의 명시 TEST port다. 실제 closed/unlinked mmap·nonleader map_files 경로 시험도 GPU mapping/전체 host census 수용과 구분한다. 데이터 payload·외부 프로세스 명령행·자격은 수집하지 않는다. 기존 signed Raw·wire/record ID·physical/fence/ALL·중앙 회계 계약은 바꾸지 않는다.

최종 관련 시험·수집/실행 구분·고정 source·wheel·보존 해시는 [봉인 증거](../evidence/task-file-view-consistency-2026-10-20.json)를 따른다. fixture의 `closed`는 열거 전 부재로 명확히 하고, 열거 후 ENOENT는 새 실패 시험으로 고정했다. 예비 통과를 최종 source의 통과에 합산하지 않는다. 기존 SQL001..062·uv.lock·원본11·동결45·역사적 서명 원문과 보존35DB·Unknown180/source196/oldGap/Credit/slot을 보존한다.

**다음 개발·시험 P1-O3/R2-A:** 현재 view와 별개인 실제 사용자 open-file-description/process birth·dup/fork/shared table/SCM queue/위임의 사건 계보를 원래 native/typed 세대·source/S1에 직접 결속한다. 이번 메타데이터 비교를 그 증명으로 대체하지 않는다. 다른 constructor/MIG·exact580 완전 inventory·독립 allocation/end/fence·pool/firmware 지연 완료와 원래 live source 실제 수용이 남았다. 이어 같은 실제 사용자 GPU/LWS의 기존 중앙 **비영 정산/지원 다중노드 → 동일 설치 P2 → 고정 P3/RC·최종 안정 source 전수**로 종료한다. 같은 승인/ALL3/OS 반복·진단 승격·oldGap/Unknown 소급·새 source/project 우회·선택 기능 확대0·**첫 배포판 미완료**다.
