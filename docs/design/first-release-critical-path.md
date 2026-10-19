# v0.771 — 첫 배포판의 필수 경로와 공용 큐 연구 분리

v0.770 다음 작업에 적힌 “실제 큐 생성 이전 관측”을 모든 사용자 실행의 필수 선행 조건으로 읽으면 안 된다. 이번 보정은 **제품 완료 조건을 줄이거나 물리 가드를 완화하는 변경이 아니다**. 원래 목표의 source 신원·실행 전 내구 원문·현재성·독립 allocation/end/fence·실제 비영 정산은 그대로 필수다. 기존 생산 코드는 아래 경계를 이미 유지하므로, 생산 수정을 발명하지 않고 회귀 시험과 개발 우선순위를 바로잡는다.

## 코드가 실제로 요구하는 것

| 구분 | 현재 코드·계약 | 보정한 해석 |
| --- | --- | --- |
| 공식 release 실행 선언 | `runtime_gpu_host_execution.inputs`의 physical driver·독립 deadline/fence/physical source | 필수. RM 진단으로 교체 불가 |
| GSP origin·RM history | `runtime_gsp_origin.opt_in`, 선언의 선택 필드 | 기본 필수 아님. 선택하지 않은 관측을 새 전제조건으로 추가하지 않음 |
| 선택한 target capture | physical producer의 `_target_observation` | 선택 뒤 실패/누락한 capture를 없었던 것처럼 제거할 수 없음 |
| 실제 physical fact | 같은 원래 source/claim·현재 권한·kernel end/deny·host FD/VMA·적격 driver inventory 재검사 | 계속 필수. queue birth·Free0·quiet·ACK로 대체 불가 |

신규 `test_first_release_required_boundaries.py`는 기본/선택 V6 선언에서 global queue opt-in이 없어도 선언을 해석할 수 있고, 이 경우에도 ALL invalid-argument 거절이 유지되며 RM diagnostic은 release 실행을 켤 수 없음을 검증한다. 선언 수용은 실제 GPU 실행 허가가 아니다. TEST ELF는 실제 R580/클러스터 수용이 아니다.

## 현재 환경과 공개 코드가 바꾼 판단

같은 승인 Spark의 현재 cluster/node/boot·helper UID/권한·기존 설치를 전후 대조했다. `/proc`를 읽기 전용 집계해 persistence1프로세스/FD6, Xorg1/15, gnome-shell1/12, 기타3/29의 GPU char-device FD 링크를 확인했다. 총62링크·481프로세스 조사·미확인/접근 오류 집계0이다. 동시 소멸한 경로는 제외하므로 이 숫자를 안정적인 전체 census로 표시하지 않는다. PID·임의 프로세스 이름·명령행·FD 경로·자격·메모리 내용은 내보내지 않았다. 이 수치는 자원 개수·큐 수명·idle·반환/fence 증거가 아니다. 서비스 중지/reset·GPU ioctl/NVML·hook·host/DB 변경0이다.

봉인된 NVIDIA580 archive의 `kernel_gsp.c`·`message_queue_cpu.c`를 원본 bytes와 대조했다. 선택한 공개 call chain은 GPU engine 구성→RPC infrastructure→queue init, engine 파괴→RPC infrastructure free→queue cleanup이다. collection은 `pKernelGsp->pMQCollection`에 유지된다. 사용자마다 새 native Root를 만드는 것과 공용 GPU engine queue의 생성을 동일시할 수 없다. **모든 init/reset 경로·현재 queue의 출생/수명을 증명한 분석은 아니다.**

따라서 사용자 Root 생성/Free 시험을 반복하면서 공용 큐 birth를 기대하거나, 그 양성을 만들기 위해 GUI·persistence를 중지하는 것은 현재 필수 경로가 아니다. 그런 유지보수는 관련 실행 외 영향을 가지며, 실제 필요와 허용 범위를 먼저 대조해야 한다. 이번에는 하지 않았다. 현재 FD 보유 역할은 자동 신뢰 whitelist가 아니며 기존 infrastructure 역할을 확장하지 않는다.

현재 실제 library SHA가 고정된 R580의 ALL=3 거절은 [기존 공개 입력 분기 분석](current-arm-r580-mode-diagnosis.md)에서 GPU별 dispatch 이전에 확인했다. GUI를 중지하거나 같은 ALL을 재호출해서 그 입력 기능을 추가할 수 없다. 이번에는 해당 ALL 호출·OS/driver 교체·완료한 설치/V6 실험을 반복하지 않았다.

## 다음 구현의 직접 목표 — P1-O3/R2

1. **명시적인 exact580 지원 inventory/physical 계약 후보와 생산 경로**를 우선한다. 기존 RM v1은 계속 진단이며 자동 fallback·ALL 삭제/부분 목록 합집합·통계0 승격은 없다. 대상 실행에 대한 context-less/공유·복제·import/위임·기존 pool·지연/GSP·실패/포화/MIG/PID birth 경계와 소유권을 닫아야 한다. 적격성이 없는 동안 현재 공식 실행은 계속 거절한다.
2. 같은 원래 실행의 **native 효과 이전 source/S1/current**와 독립 allocation/end/fence·host FD/VMA를 결속한다. per-execution 자원 생성·재실행 차단·정리는 필수다. 공용 큐 증거가 후보 backend의 특정 공백을 닫는 데 필요하다면 그 공백과 유효 범위를 먼저 명시한다. 조용한 borrowed 큐를 birth로 채택하거나 새 source로 oldGap을 소급 증명하지 않는다.
3. 적격 backend와 원래 중앙 심사를 통해 같은 사용자 GPU/LWS의 **비영 usage/release·원장/Credit** 및 지원 실제 다중노드를 수용한다. 이어 동일 설치 P2 공식 offline/TLS/분리 DB/API·CLI·worker/복구 → 고정 P3 장애·upgrade·backup/restore·source 회수·RPO/RTO·runbook/RC·최종 안정 source 전체 회귀로 종료한다.

이 순서는 실제 배포에 필요한 backend 대신 진단 profile을 계속 확장하는 반복을 피하기 위한 것이다. 새로운 회계기·상태 권위·optional UI/기능·host 조건을 추가하지 않는다. 기존 queue collector와 Unknown 해석은 보존하고, 과거 합성/로컬/실제 근거의 수준을 다시 매기지 않는다. **첫 배포판은 아직 미완료**다.

## 실행·보존 기록

[봉인 증거](../evidence/first-release-critical-path-2026-10-19.json)의 고정 source1833은 기존1832와 동일하고 새 TEST1개만 추가된다. **관련7파일252수집/실행/통과·신규5 포함·실패/오류/skip0·warning2**, 200.17초·정적5+회귀1명령exit0·전체757파일23574수집만/최신 전수0이다. 초기 TEST source 항목명을 `allocation_end/execution_fence`로 잘못 적은2실패/3통과는 원래 계약의 `independent_deadline/launch_fence`로 보정하고 보존했다. 생산 계약 변경이나 초기 결과 중복 가산은 없다.

현재 환경/FD 역할과 library 데이터 확인은 각각22명령·합44명령exit0이다. library2205200byte의 SHA는 기존 공개 R580 bytes와 같으며 로드/ALL 재호출0이다. 공개 source2파일은 봉인 archive와 같고 선택한 call-chain assertion5개가 통과했다. 이5개는 pytest5건/실제 GPU 시험5건이 아니다. audit `362d16130c1eede7a18cfaa4da071488e72b345a9f88860f453ec9d32e1c4cb8`/result `bd0ae3d751d490b4838898b22b6c76295c34554f1bbbbfc84c4f2d44aefc71a5`/raw76·JUnit/nodeid·전후 source SHA를 대조했다. 소유 pytest/새 fixture PG 잔여0·보존DB 신호/시작/정리0이다.

SQL001..062·uv.lock·원본11·동결45·역사적 서명·기존22prefix·보존DB35·Unknown180/source196/oldGap/Credit/slot은 보존한다. 이번 GPU 실행·원래 source/S1·physical·비영 정산·새 설치 수용은0이다. 검토/커밋/main clean은 같은 root의 `review-result.json`/`postcommit.json`에 기록한다.
