# 공식 NVML 사전검사의 원래 호출자·metadata 프로세스 수명 분리

2026-10-19 KST·v0.748·schema062·기준 `3fc39bb`. **P1-O3/R2**의 필수 preflight 복구 보정이다. [봉인 증거](../evidence/nvml-preflight-process-lifetime-2026-10-19.json), [실제 shutdown 뒤 FD 잔존](rm-contextless-client-visibility.md), [실제 CUDA/context 대조](rm-cuda-memory-visibility.md)를 따른다. 새로운 inventory/physical/정산 profile이나 회계기는 아니다.

## 결함과 구현

이전 실제 Spark에서 NVML shutdown0 뒤에도 metadata FD6개가 남았다. 공식 `probe_execution()`은 같은 원래 실행 프로세스 안에서 NVML을 초기화해 후속 native 실행에도 그 수명을 남길 수 있었다. 임의 FD 번호 닫기·dlclose·GPU reset 대신 **NVML metadata만 fresh exec**로 격리했다. shutdown 성공 자체를 FD 전부 정리나 GPU 반환으로 부르지 않는다.

기존 installer가 source bytes/SHA를 검증한 같은 preflight 코드를 `__committed_probe_code__`로 전달한다. 새 child는 동일 Python의 `-I -B`·환경 allowlist·close_fds와 자기 SOCK_SEQPACKET 한 endpoint만 받는다. incoming tenant provider/source를 선택하는 API는 없다. packet SHA는 전달 동일성 검사이며 새 신원/권위 인증기가 아니다. 원래 frame의 동적 namespace3개에 타입만 명시해 정적 검사를 보정했다.

현재 권한·원래 PID/TID/custody의 기존 current callback은 부모의 원래 호출 thread에 남긴다. child의 기존 `probe()`가 원래 검사를 요구할 때마다 순서 번호→부모 현재성 재검사→같은 endpoint ACK를 거친다. callback 전후 PID/TID를 검사하고 fork 자식은 부모 Popen을 기다리거나 종료할 수 없다. child에는 원래 authority 객체/lock·중앙 토큰을 옮기지 않는다. GSP/capture 호환성은 원래 부모에서 먼저 검사하고 기존 mandatory ALL은 그대로다. 이 사전검사가 아직 생성되지 않은 원래 S1을 인증했다고 주장하지 않는다.

최대64KiB canonical packet·단조 sequence256 상한·30초 관측 deadline이며 비정상 순서/중복키/초과/비정수·잘못된 report·추가 응답은 거절한다. 성공은 닫힌 원래 report **및** EOF **및** 자기 Popen 실제 exit0 뒤의 원래 현재성 재검사를 요구한다. 오류는 기존 whitelist API 이름/숫자 status만 전달한다. raw exception/library 오류·PID 목록/메모리 row·FD 경로·비밀을 응답하지 않는다. EOF/timeout/error에는 새 child 재시도나 fallback이 없다. 실패 정리는 원래 자기 metadata Popen만 reap하며 필요한 경우 그 child만 kill한다. timeout은 관측 실패이지 사용자 GPU/Unknown 반환 근거가 아니다.

기존 low-level `probe`, `nvml_ok`, `NVMLCallRejected`, `check`의 AST가 기준 commit과 동일함을 대조했다. root/library pin·ALL mode3/ABI·device-count/포인터/현재성·shutdown/오류 분류·readonly report와 `quiescence_verified=false`, physical/execution/accounting authority=false를 유지한다. RM diagnostic 승격·부분 compute/graphics/MPS 합집합·ALL 삭제·새 source/key/epoch/table/journal/회계기는 없다.

## 실제 로컬 실패·경쟁·재시작 시험

신규 `test_runtime_first_driver_process.py`의23건은 실제 local exec/socket/FD·fork/thread와 기존 **TEST ELF**를 사용한다. TEST ELF의 init은 `/dev/null` FD를 열고 shutdown은 닫지 않도록 해 metadata 수명 결함을 재현한다. root/library path/hash adapter는 TEST 소스 뒤에만 붙이고 실제 GPU/NVML/source 권위로 표시하지 않는다.

반복1/3회의 부모 FD 불변·원래 thread의 current·동시 worker2·fork callback의 부모 child 비침해·init/ALL invalid-argument/not-supported/no-permission/shutdown 오류·현재성 상실·cached current 거절·공식 capsule source 사용/부모 probe 미호출·잘못된 canonical/sequence/oversize/authority report·spawn/입력 상한 실패를 검증했다. 기존 ABI35건과 GSP 순서 시험은 해당 low-level 함수에 직접 TEST 연결하도록 명시했고, 새 subprocess 시험과 섞어 실제 GPU 수용이라 부르지 않는다.

첫 sandbox stage는 SOCK_SEQPACKET send EPERM으로10실패/45통과였다. 정상 UID stage55통과·이후22통과는 중간 결과로 가산0이다. 최종 고정 source의9파일은 처음224통과/2실패/26setup오류·coordinator exit1이었다. 실패28건은 모두 기존 first-kubelet TEST에서 길어진 `/tmp` socket 경로가 기존107byte 상한을 넘은 경우다. 진단은 `_rpc_inputs` line214·경로119byte를 확인했다. 초기 진단 runner의 없는 부모 directory 오류도 보존했다. 제품 상한/권한을 바꾸지 않고 새 짧은 `/tmp/gp759.NwW56j/p`에서 같은 소스의 그28건만 재검증해 **28통과·exit0**을 확인했다.

최종 선택은 입력 hash 불변인 나머지8파일224건 + 같은28개 ID의 대체 결과다. **관련9파일252수집/실행/통과·신규23 포함·실패/오류/skip0**이며 초기 실패/중간/이전 소스 통과를 합산하지 않는다. 전체 **704파일22414수집만·최신 전수 실행0**이다. collection/Ruff/format/mypy2생산파일/design/diff6명령과28건 대체 명령의 선택7명령 exit0을 대조했다. 새 `/tmp`의 로컬 fixture만 사용하며 DB35는 접근하지 않는다.

## 실제 Spark metadata 대조와 제한

실제 직전/직후 같은 cluster/제품 namespace/node/helper UID·boot·Ready/restart2, root capability·kernel7.0.0-1019·loaded module580.178.04를 확인했다. 이미 승인된 helper와 불변 V6 prefix·manifest, NVML library SHA `7370807084c21b4a71a8a3b8a4877547975800c1ef1a933b31b3e0ed9e01c53b`를 확인했고 새 설치/권한/hook/GPU application/DB 변경은 없다.

첫 공식 `probe_execution` 진입은 **구형 설치물에 `runtime_gsp_origin` 모듈이 없어 NVML 전 실패**했다. 이를 성공이나 최신 전체 설치 수용으로 재해석하지 않는다. helper UID를 재확인한 뒤 같은 source SHA `c0be1372de569507228a38307310dc4a23feac946b50eac70cd7951c55aa913f`의 격리 metadata port를 직접 검증했다. 이는 전체 공식 native 기동이 아니다.

직접 port는 부모 current14회·자기 child terminal 확인 뒤 **ALL API status2 거절**을 유지했고 부모 FD집합은 복원됐다. child 재시도/부분 fallback·GPU/정산 권위0이다. R580 ALL 지원 문제가 해결됐거나 새 RM 대안이 적격화된 것은 아니다. actual-v2/be62f4 exit0은 이 거절/FD 수용의 성공이며 첫 actual/6c85d0 exit1은 별도 보존한다. Kubernetes12시도/11성공/1실패·전후 namespace/node/helper가 같았다.

## 검토·보존·다음 개발과 시험

audit4312da exit0·SHA `895b777ba50fd9b8b840ad64c6e72f708fb048198c6f67d165a7c9066bb8107f`는 JUnit 고유ID/대체28·source1751/이전1746불변/생산2·TEST2보정/TEST1신규·low-level AST·보존45/원본11/SQL001..062/uv.lock·실제 전후 환경/닫힌 오류/원문 해시를 대조했다. private 기록 `/tmp/gp759-nvml-process.kben39Tg`는 보존한다. 제품718·Unknown180/source196/oldGap 본체·보존35DB·중앙 정산 새 조회/변경/해제0이다.

1. **P1-O3/R2:** 새 고정 payload에서 공식 preflight/원래 source/S1 capture·기존 raw/headACK/archive를 수용해야 한다. 구형 capsule에 없는 모듈을 임시 우회하거나 최신 설치물로 재명명하지 않는다. 별도 OS-copy2hook 영향 답변은 V6 4hook 승인으로 대체하지 않는다.
2. exact580의 새 명시적 inventory 계약 가능성·포화/MIG/오류/PID churn·공유/위임/지연/GSP 및 독립 전체 allocation/end/fence/host FD-VMA는 미완료다. 이번 metadata process 정리로 이 조건을 낮추지 않는다.
3. 같은 사용자GPU/LWS·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드→동일 설치P2 offline/TLS/분리DB/API·CLI·worker/복구→고정P3/RC·안정 source 전수/달라진 payload·같은 설치 수용이다. 완료 V6/OS/과거 전수 반복·선택 기능0·첫 배포판 미완료다.
