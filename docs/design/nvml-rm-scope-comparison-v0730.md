# v0.730 — NVML ALL·RM 조회 범위의 공개 정적 대조

2026-10-18 KST. main/source f6f698f / schema062 고정. [봉인 근거](../evidence/nvml-rm-scope-comparison-v0730-2026-10-18.json). **새 physical backend 구현·Spark580 동등성·실제 사용자 GPU/정산 수용은 아니다.** 승인된 V6 전달/설치/추가4hook·전체 owner-loss는 v724/v726에서 이미 완료했으므로 반복하지 않았다.

## 새 근거가 바꾸는 판단

ALL이라는 이름만으로 RM보다 더 넓은 자원을 조회한다고 전제하지 않는다. NVIDIA 서명 InRelease→Packages.gz→정확한 공개 ARM64 `libnvidia-compute 610.43.02-1ubuntu1`→NVML ELF SHA를 확인했다. 라이브러리는 **설치·로드·실행 없이 데이터로만** 분석했다. host ELF·커널 주소·자격을 반출하지 않았다. 개발 호스트의 해시 고정 LLVM만 디스어셈블러로 로드했다.

| 확인한 정적 연결 | 범위와 한계 |
| --- | --- |
| 이름으로 찾은 non-vGPU mode mapper의 mode3 분기 | idType CLASS0·Subdevice0x2080을 선택. mode2/MPS와 vGPU는 다른 분기 |
| 같은 정적 process-interface table | mapper slot24·device detail slot40·RM detail slot48이 일치. **현재 실제 GPU가 그 table을 선택했다는 증거는 아님** |
| RM detail의 직접 호출·고정 control wrapper | GET_PIDS0x2080018d/3812바이트·GET_PID_INFO0x2080018e/14408바이트. 기존 RM 진단과 같은 query 후보 |
| NVML detail의 메모리 변환 | private+shared-owned 및 protected private+shared-owned 합계. 기존 RM 원문은 shared-duped까지6필드를 보존하고 오류/불안정 목록을 거절하므로 원문·오류 처리까지 같지는 않음 |

공개 [610 ABI](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/610.43.02/src/common/sdk/nvidia/inc/ctrl/ctrl2080/ctrl2080gpu.h)의 CLASS/Subdevice 조회는 context 유무와 무관한 PID 범위를 명시한다. 같은 헤더의950 PID/200 PID-info 한계·구조체 크기와 정적 control을 대조했다. exact580의 봉인 source에 있는 internal/kernel client 제외는 그대로다. 따라서 **그 제외 사실만으로 RM을 ALL보다 열등하다고 단정할 근거는 부족하다.** 반대로 이번610의 정적 경로만으로580의 실행 동등성이나 전체 대상 자원 완료를 증명한 것도 아니다. 전체 kernel client 부재·global heap0을 새 조건으로 추가하지 않는다.

직접 호출이 없는 wrapper나 이웃 함수만으로 경로를 확정하지 않았다. 초기 이웃 함수 가설은 mapper가 아니었고 원문을 보존했다. 이후 이름 참조·FDE 범위·branch 목적지·독립 RELA table 재해석으로 대조했다. constant scan377개 함수는377개 시험/완전 call graph가 아니며, 최종 **24개 정적 assertion 통과**만 별도 집계한다. 새 pytest0이다.

## 현재 실행·권위 경계

기존 RM 진단 profile의 physical 거절·NVML 고정 ALL gate·원래 physical fact/독립 allocation/end/fence/host FD-VMA·현재 권한/CAS·S1/raw/archive/headACK·중앙 usage/release/원장/Credit은 변경하지 않았다. API 실패 뒤 자동 fallback·기존 원문 재분류·source/key/epoch 회전·예약/정산0이다. 새 profile 구현에는 exact580의 실제 범위·성공/실패·위임/공유/기존 pool/지연/GSP 자원 경계와 원래 source/current 증거가 필요하다. 균형 V6 counter·free/close 복귀만으로 대신하지 않는다.

generic driver GPU 지원 목록은 DGX Spark OS의 검증된 전체 stack 수용과 다르다. [NVIDIA DGX OS 지침](https://docs.nvidia.com/dgx/dgx-os-7-user-guide/additional_software.html)과 대조하며610 공개 package 분석을 Spark driver 교체 승인·필수 업그레이드로 해석하지 않았다. 이번 OS/driver/host 권한·hook·클러스터 변경0이다.

## 같은 전체 회귀와 보존

원래 **57080**·8worker·main f6f698f/source1713 그대로다. collection681파일21525건이며 이번 봉인 시점 **1552 call/1552 teardown/1552 call pass·관측 실패/오류0**이다. **부분 snapshot이지 최종 전수 통과가 아니다.** coordinator/8worker의 원래 PID·birth·명령 생존과 complete-line prefix SHA를 보존했다. 이전21512/관련442 가산0·재시작/신호/timeout 변경0이다.

원래 reader가 실행 중이므로 main은 clean/frozen·기록은 별도 문서 작업트리에서만 검증/검토/커밋한다. reader 실제 종료 전 main 통합/후보 승격0이다. production/TEST 변경0·SQL001..062/uv.lock·원본11/동결45 불변·보존35DB 접근0이다. 제품718/Unknown180은 v728 역사적 실제 근거를 참조하며 이번 새 current 조회로 표시하지 않는다.

## 다음 개발·시험

1. **P1-O3/R2:** exact580의 동일 query 후보를 새 명시적 적격 profile로 구현할 수 있는지 범위·오류·완료 계약을 확정한다. 기존 diagnostic profile 승격/ALL 삭제는 하지 않는다. 실제 root/현재 신원·MIG/partition·경쟁 PID/공유·지연/실패를 확인하고 독립 allocation/end/fence/전체 FD-VMA와 원래 source/S1를 연결해야 한다. 불필요한 unrelated kernel/global heap 조건은 추가하지 않는다.
2. **CI:** 같은57080/8worker 실제 종료 뒤 collection/phase/report/JUnit·모든 실패·source 전후SHA를 감사하고 문서 branch를 통합한다. 관측 timeout을 종료나 새 전수 실행 근거로 삼지 않는다.
3. 같은 실제 사용자 GPU/LWS→기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드 학습/추론·진척/ETA/중지/drain→동일 설치P2 공식 offline/TLS/분리 DB/API·CLI·worker/복구→고정P3 장애·upgrade·민감 backup/restore·source 회수·RPO/RTO·runbook/RC·최종 고정 소스 회귀를 수용한다.

첫 팀 배포판은 미완료다. OS/설치/hook 반복·선택 기능 추가·Unknown180/oldGap 해제·새 회계기·WS1 단독 목표 축소0이다.
