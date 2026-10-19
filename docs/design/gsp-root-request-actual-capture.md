# 실제 GSP 요청 제한 수집·NV01_ROOT 해석 보정

2026-10-19 KST·v0.753·schema062·기준 `2e9afb7`. [봉인 증거](../evidence/gsp-root-request-actual-capture-2026-10-19.json). **P1-O3/R2의 실제 component 수집**이며 원래 사용자 source/S1·전체 allocation/end/fence·정산 수용은 아니다.

## 승인과 실제 영향

사용자가 앞서 명시한 범위를 승인했으므로 v752의 추가 관측 승인 대기는 해소됐다. 같은 개발용 Spark/기존 helper에서 실행했으며 같은 범위를 다시 질문하지 않는다. global `os_mem_copy` entry/return 2개, private map328byte, 관측 FD 최대8개, attempt당 arm RUN1회다. 실제 필터는 helper 자신의 cgroup level4/inode15169이며 root 전체 cgroup을 사용하지 않았다. 자기 검증 child가 발행한 첫 function103 요청의 prefix112byte를 진입/반환 각1회 보존했다. params[]·다른 사용자 원문·kernel 주소·private map pointer/stamp·host ELF는 반출하지 않았다.

전후 cluster/제품 namespace/노드/helper UID는 v752와 같았다. Spark boot `740756ad-e5bb-4547-8f43-85c3dba85604`, kernel7.0.0-1019-nvidia, loaded NVIDIA/UVM580.178.04, CPU0..19와 기존 root capability를 확인했다. helper는 `gpu-operator/nvidia-container-toolkit-daemonset-jg55w`, UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`·Running/restart2였다. source·권한/RBAC·notrace/sysctl·OS/driver·host 설치 설정을 바꾸지 않았다. GPU limit 목록의 부재를 idle/반환 증거로 쓰지 않았다.

## 실제 거절 원인과 한정 보정

첫 attempt는 실제 attach/arm과 같은 자기 worker의 전후112byte 일치, phase2/depth0/errors0/pending clear 및 link/miss0까지 도달했다. 그러나 기존 decoder가 object/class 양수만 허용해 `origin-metadata`로 거절했다. 초기 own child는 EOF를 받아 context 정리 finally를 거쳐 exit1이었고 명시적 destroy status receipt는 없으므로 성공한 사용자 GPU 정리로 표시하지 않는다. 관측 FD8개는 닫혔고 parent FD집합은 복원됐다. 이 실패/원문은 삭제하거나 최종 성공에 가산하지 않았다.

고정 NVIDIA580.178.04 archive의 [class 선언](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/common/sdk/nvidia/inc/class/cl0000.h)에서 NV01_ROOT=0을 확인했다. [RPC 원문](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/vgpu/rpc.c)의 `rpcRmApiAlloc_GSP`도 root class의 직렬화를 명시한다. 해당 두 원문과 generated metadata header를 고정 archive SHA `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`의 bytes와 대조했다. 실제 관찰된 것은 parent/object/class0·client 양수·length64·paramsSize120의 **root 생성 요청**이었다. GPU memory object·성공 allocation·Free binding을 발견했다고 확대하지 않는다.

[해석기](../../packages/agent/src/gpu_platform_agent/gsp_allocation_origin.py)는 parent/object/class가 **모두 0인 닫힌 root 형태**만 추가로 보존한다. 기존 양수 object/class 경로, client 양수/count/length/reserved·ABI·current 검사를 유지한다. object/class의 부분적인 0 조합은 여전히 거절한다. checksum/source 인증/성공 allocation/generation/physical/회계 권위는 불변 false이며 variable paramsSize로 params[]를 읽거나 truncated checksum을 검증하지 않는다. emitter/Scope/초기 map/loader/Free binding/회계는 바꾸지 않았다. [신규10회귀](../../tests/test_gsp_allocation_origin.py)는 실제 비밀이 없는 합성 shape로 양성3·경계 거절7과 완료 기록 동결·false 권위를 검증한다.

## 보정 뒤 실제 양성

두 번째 attempt는 같은 범위의 새 자기 세션이며 첫 attempt의 모든 observing FD를 닫은 뒤 시작했다. 전후 최대 동시 관측 FD는8, attempt별 map1/entry·return2/arm RUN1/선택224byte이며 두 attempt 전체 private prefix는448byte다. 서로 다른 두 요청을 한 allocation generation으로 결합하지 않았다.

보정된 decoder 함수의 정확한 현재 source SHA를 전달해 **독립 메모리 namespace**에서 실행했다. 기존 installed module을 monkeypatch하거나 host 파일을 덮어쓰지 않았다. 설치된 v749 prefix/manifest는 그대로이고 actor와 decoder가 current whole payload와 다름을 명시했다. 관측 emitter/Scope/loader 등 사용8모듈의 manifest SHA와 decoder 외 origin 선언의 AST 동일성을 대조했다. 따라서 최신 whole payload 설치·원래 actor/S1 통과라고 표시하지 않는다.

실제 첫 요청에서 ARM LR/x19/4096byte copy/ancestor cgroup/worker 필터를 통과해 entry·return의112byte 전체가 일치했다. current32, phase2/depth0/errors0/pending clear, baseline/final link2 동일·kernel/BPF miss0, trace close true·parent FD집합 복원을 확인했다. CPU0..19의 online 집합은 고정됐지만 모든 CPU에서 workload를 실행한 coverage matrix는 아니다. 이 한 frozen request는 연속 inventory/후속 generation/전체 이력을 증명하지 않는다.

그 뒤 자기 CUDA16KiB 전체 byte 왕복, API15회 status0, Free0→context destroy0→child exit0을 확인했다. GPU kernel launch/IPC export0이다. SDK 정리 성공·miss0·프로세스 종료·복사 일치를 물리 반환/fence/원래 사용자 정산 권위로 승격하지 않는다. 다른 사용자 프로세스나 FD를 정리하지 않았다.

## 검증·다음 티켓

실제 Kubernetes14명령 중13exit0/초기 capture1exit1이며 최종 capture exit0·stderr0이다. local red는3실패/7통과/95deselected, 중간 green105는 보존하되 최종 관련 통과 수에 별도로 더하지 않는다. 최종 **관련11파일565수집/실행/통과·신규10 포함·실패/오류/skip0·warning23**, 전체 **704파일22448수집만·이번 source 전수 실행0**이다. 고정 source17명령 모두exit0·audit e23884 exit0·raw126참조이며 감사 SHA `e61fd858fe561928d2d73f49550fb5fe1fc66a60b5ccdfb599f5afed2dcc3f83`/결과 SHA `7cc72643c33feb231680495aaa4fdaa99a750731223bb1bcac4094b41f0c0c59`로 봉인했다. 수정 전 harness는 보정 전에 intent SHA로 고정했고, 보정된 script에서 역변환한 정확한 원래 bytes SHA도 대조했다. 합성 CPU bytecode/센서 시험과 실제 signed S1/SQLite·새 `/tmp` PostgreSQL/API 시험, 이번 Spark 실제 component 수집은 구분한다. **전체 수집은 전수 통과가 아니다.**

보존35DB·제품 Unknown180/source196/oldGap·예약/Credit/호출 slot·중앙 usage/release/원장은 새로 조회·변경·해제하지 않았다. source1751 중 생산1/TEST1만 수정했으며 SQL001..062/uv.lock·동결45·원본11을 보존한다. 승인된 수집이 가능함을 확인했으므로 같은 승인/readonly/OS 작업을 반복하지 않는다.

최종 문서 review의 초기2거절도 시험 통과에 가산하지 않는다. public 증거 초안에서 JavaScript JSON 변환이64bit worker ID를 반올림해 엄격한 원본 동등성 검사에 걸렸고, 감사 JSON을 숫자 변환 없이 원문 그대로 복사해 고쳤다. 원래 private 원문/감사 bytes는 불변이다. 주소 검사는 기존 CPU TEST의 UINT64 sentinel을 오탐해 신규 도입 행만 검사하도록 바로잡았다. warning23 중22개는 기존 testclient deprecation이고1개는 의도적인 multi-thread/fork deadlock 거절 회귀의 Python deprecation이다. unhandled-thread 오류를 숨긴 것이 아니다.

다음 **P1-O3/R2**는 최신 고정 payload의 **원래 source/S1/module custody→실제 제한 수집→기존 내구 raw/headACK/archive** 결속과 철회/유실/재시작이다. 이번 unqualified component label을 실제 source로 채택하지 않는다. root 요청만으로 GPU object/성공 generation을 얻었다고 하지 않으며 exact580의 적격 전체 inventory·독립 allocation/end/fence/FD-VMA와 mandatory ALL의 기존 status2 문제는 별도 미완료다. ALL 삭제/부분 목록 fallback·보호 우회·Unknown 소급 해제는 없다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드→동일 설치P2 offline/TLS/분리DB/API·CLI·worker/복구→고정P3/RC·안정 source 전수/달라진 payload/같은 설치 수용으로 닫는다. 선택 기능0·첫 배포판 미완료다.
