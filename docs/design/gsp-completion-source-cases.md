# GSP 해제 완료 경로 — 원문 CPU 모델과 현재 관측 적격성

2026-10-19 KST·개발 v734 추가 검증·schema062. main443d691/source c74f51a 고정. [봉인 원문·22 MODEL·현재 읽기·독립 감사](../evidence/gsp-completion-source-cases-2026-10-19.json). **새 physical backend·실제 firmware/GPU 반환·사용자 실행/정산 수용은 아니다.** 이전 V6 전달/설치/추가4hook/owner-loss를 반복하지 않았다.

## 이번 근거가 바꾸는 다음 구현

기존 OS/typed free 균형에 GSP 성공을 추정해서 붙이거나, 상위 cleanup 성공을 전체 자식 성공으로 해석할 수 없다. exact580의 GSP free는 실제 전송/응답/firmware 상태를 검사하는 구체적 경로를 갖는다. 그러나 그 후보 함수들은 현재 kernel의 기존 notrace 적격성 조건을 통과하지 못한다. 따라서 **이 함수들의 hook을 추가하는 경로는 현재 구현 후보에서 제외**한다. 더 큰 RBAC/capability를 요청하거나 notrace/커널 설정을 바꾸지 않는다. 모든580 대안이 불가능하다는 결론은 아니며, 다른 공식 완료 출처가 입증되기 전 기존 RM/V6 진단을 새 physical profile로 승격하지 않는다.

## 공개 원문 그대로 연결한 CPU 모델

봉인 NVIDIA580.178.04 archive SHA와 원문6파일 bytes를 대조했다. helper5개와 macro1개를 수정 없이 추출하고, MIT 고지와 명시적 CPU MODEL adapter로 연결했다. allocator/map/iterator/GPU/전송·응답·상태를 adapter가 제공하므로 실제 kernel 객체/firmware/실행 귀속을 증명하지 않는다. GSP의 non-virtual free 조건만 실험하며 vGPU hibernation/profiler 분기를 실제 지원으로 일반화하지 않는다.

| 원문 경로 | 검증한 조건부 의미 | 대체할 수 없는 증거 |
| --- | --- | --- |
| `rpc_common.c` → `rpcRmApiFree_GSP` | GSP physical RMAPI의 명시적 Free dispatch·lock 승격/header 실패 처리 | 현재 모든 자원의 실제 dispatch/귀속 |
| `_issueRpcAndWait` | send 오류·BUSY→GENERIC, receive timeout, firmware result 오류/VMIOP 변환·성공 구별 | 실제 호출/응답·전체 자원 수명 |
| `serverFreeResourceRpcUnderLock` / `NV_RM_RPC_FREE` | 필요한 firmware free 호출과 비대상/no-RPC의 NV_OK를 구별해야 함 | wrapper의0만으로 firmware 요청 성공 |
| `clientFreeResource_IMPL` | RPC 실패/RESET 뒤에도 로컬 object destructor와 ref 정리가 진행 가능 | free/반환 수 균형만으로 firmware 성공 |
| `serverFreeDisabledClients` | child tree 반환 오류를 검사하지 않아 상위 NV_OK 가능; budget MORE/다른 drainer IN_USE 구별 | 상위 drain0만으로 모든 자식 성공·현재 실행 완결 |

[RPC 원문](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/vgpu/rpc.c), [Free wrapper](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/rmapi/alloc_free.c), [client 파괴](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/libraries/resserv/src/rs_client.c), [disabled-client 정리](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/libraries/resserv/src/rs_server.c)를 source bytes와 함께 보존했다. 추출된5helper/1macro는 최초/보정 모델 모두 같은 SHA다.

최초 compile exit1은 MODEL의 NV_MIN 정의 누락과 원문 wrapper의 unused pServer parameter 경고였다. 최초 C/오류를 보존했고 adapter macro만 추가했다. 원문 그 함수 앞뒤에만 unused-parameter 진단 pragma를 두어 원문을 바꾸지 않았다. 다른 Wall/Wextra/Werror와 ASan/UBSan/LSan은 유지했다. sanitizer/실패 기대값/제품 검사를 약화하지 않았다.

최종 compile actual exit0·같은 바이너리의 **22선택/22실행/22통과·각 exit0/stderr0**다. lock/header/send/busy/receive/firmware 오류·RESET·no-RPC 분기·invalidated/missing/TLS 실패·상위 child-error 무시/MORE/IN_USE를 구별한다. 이22는 CPU MODEL이며 pytest/현재 전수/실제GPU 통과에 합산하지 않는다.

## 현재 Spark의 읽기 전용 대조

원래 helper UID/단일 container/imageID/restart2·node UID/boot/kernel7.0.0-1019-nvidia/ARM64·loaded module build ID/srcversion을 실제 전후 대조했다. 기존 prefix의 Python으로 **읽기 전용 exec3회**와 각 GET guard만 수행했다. BPF 부착/기존42hook 재부착·GPU ioctl/metadata/메모리 할당·Secret/DB/host 파일/권한/설치 변경0이다. Unknown/Credit을 새로 조회·해제한 것도 아니다.

첫 후보6개는 available_filter_functions에 없었다. 기존 V6의 os_alloc/free·10개 nv backing/DMA/import/SGT·dma_buf_export/kfree **14개 모두 존재**하는 양성 대조를 수행했다. kernel 설정은 KPROBES/KPROBE_EVENTS/DYNAMIC_FTRACE=y·KPROBE_EVENTS_ON_NOTRACE=false다. 기존 eligibility의 `dynamic_ftrace && !on_notrace && !in_ftrace` 조건에 후보들이 해당한다.

최초 audit는 `rpcRecvPoll`을 exact ELF symbol로 가정해 실패했다. 공개 generated header에서 이것이 object-interface macro임을 확인했고 setup의 실제 `rpcRecvPoll_IMPL`과 header2개를 archive bytes로 대조했다. 그 정확한 이름으로만 세 번째 실제 읽기를 수행했다. 실패 auditor/이전 읽기 원문은 그대로 보존한다. 공개 signed module에는 최종7개 exact symbol이 모두 있지만 현재 trace 목록에는 없다. public ELF symbol의 이름/종류만 저장하며 runtime 주소/host ELF 반출0이다.

현재 적격성 미충족은 `rpcRmApiFree_GSP`, `serverFreeResourceRpcUnderLock`, `clientFreeResource_IMPL`, `serverFreeDisabledClients`, `_issueRpcAndWait`, `rpcRecvPoll_IMPL`과 root destructor 대조 `clientDestruct_IMPL`이다. 이들을 대상으로 실제 perf/BPF attach를 시도하지 않았다. 단순 함수명 부재/노드 꺼짐/권한 재승인 필요로 설명하지 않으며, 커널 보호 우회를 완료 조건에 추가하지 않는다. wrapper source/model 성공은 실제 trace/완전 inventory 수용과 다르다.

## 보존·전수·다음 개발과 시험

독립 audit9655 actual exit0·원문 모델/모든22 raw 결과/공개 ELF/header 이름/실제 읽기·양성14/전후 신원/source1714/동결45를 대조했다. 생산/TEST/새 pytest·새 회계기/physical backend/DB schema 변경0·SQL001..062/uv.lock/원본11/Unknown180/source196/oldGap 보존이다. DB35에 접근하지 않았다.

같은 최신 전수10037/main443d691은 계속 실행 중이다. 새 봉인 snapshot은682파일21544수집·**부분795 call/795 teardown/795 call 통과·관측 실패/skip0**다.8worker PID/부모/birth/원래 명령·source1714/clean HEAD를 대조했으며 신호/ptrace/재시작0이다. **최종 전수 통과가 아니다.** 원래57080의21525실행/21524통과/실패1·exit1과 관련353·MODEL22를 가산하지 않는다. 이번 문서는 reader를 피한 별도 branch에서만 검토/커밋하고 main은 모든 reader 실제 종료까지 고정한다.

다음 **CI**는 같은10037의 실제8exit/raw/collection/순서/phase/JUnit/source 전후SHA 감사다. **P1-O3/R2**는 notrace 후보 hook/동일 OS·V6 설치 반복 대신 현재 지원 범위에서 관측 가능한 공식 완료 출처와 실행 귀속의 적격성을 확정하는 것이다. 적격 출처 없이 새 source/예약을 반복해 Unknown을 늘리지 않는다. 실제 같은 사용자GPU/LWS·원래 source/S1/raw/archive/headACK/current·독립 전체 allocation/end/fence/FD-VMA·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드 결과/진척·ETA/중지/drain이 여전히 필요하다. 이어 동일 설치P2 공식 사용자 여정/복구와 고정P3 장애/upgrade/민감 backup·restore/source revoke/RPO·RTO/runbook/RC를 수용한다. WS1 읽기 성공/CPU-only로 목표를 축소하지 않으며 첫 팀 배포판 미완료다.
