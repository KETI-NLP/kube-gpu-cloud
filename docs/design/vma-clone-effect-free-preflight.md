# clone 매핑 전 호환성 거절과 fork 직전 재검사

2026-10-23 KST · 기준 `85bceab`/4113파일 · v0.829 후속 · schema064.
[검증](../evidence/vma-clone-effect-free-preflight-2026-10-23.json) ·
[원래 clone 수명 계약](owned-vma-clone-lifetime.md) ·
[Spark 장애/복구 상태](spark-gpu-reset-interruption.md).

## 확인한 결함과 보정

기존 `probe(clone=True)`는 자기 GPU 매핑을 만든 **뒤** `OwnedVMAClone.__enter__()`에서
단일 스레드와 pidfd API를 검사했다. clone을 할 수 없는 호출자도 불필요하게 RM/매핑 경로에
진입했다. 로컬 TEST 포트의 threaded·pidfd_open 없음·pidfd_send_signal 없음3사례에서
검사 전 context/매핑 이벤트가 발생하는 실패를 먼저 재현했다. 실제 GPU 실패 재현이 아니다.

기존 조건을 `runtime_rm_vma_clone.preflight()`로 모아 명시적인 `clone=True`일 때
`_context`·ABI/driver 검사·`OwnRMUserMapping` 생성 **앞**에서도 실행한다.
`clone=False`는 이 검사를 호출하지 않으며 기존 매핑 경로를 유지한다.
이 검사는 task 수와 pidfd API의 존재/호출 가능 형태만 본다. 실제 kernel 지원·권한·
성공적인 pidfd 발급·현재 source 신원을 보증하지 않는다.

초기 검사 결과를 캐시하거나 admission 권위로 쓰지 않는다. 원래 alias 진입과 **실제 fork
직전에도** 같은 조건을 재검사한다. 그 사이 API 가용성이 바뀌면 fork 없이 거절하고 원래
IPC만 정리하며, 이미 소비한 시도를 새 wrapper로 재시도하지 않는다. 원래 mapping/소유자·
current·pidfd·pipe 검사, 원래 fork receipt/wait와 응답 유실·현재성 상실 정리 계약은 유지한다.
새 프로파일/CLI/SQL/source/회계기·외부 PID 채택·추가 GPU 동작은 없다.

## 실제 로컬 시험과 경계

보정 전 신규3사례는3수집/3실행/3실패·원래 pytest/driver exit1로 보존했다.
중간2파일48통과는 최종 결과에 합산하지 않는다. 형식/코드 안정화 뒤 다음7개 **전체 파일**을
한 원래 pytest에서 실행했다.

- `test_runtime_rm_vma_probe.py`, `test_runtime_rm_vma_clone.py`
- `test_runtime_rm_user_mapping.py`, `test_runtime_rm_shared_probe.py`
- `test_runtime_rm_cleanup_probe.py`, `test_runtime_rm_root_lifecycle_probe.py`
- `test_runtime_first_vma_preflight.py`

**427수집/427실행/427통과**, 신규6·1281phase·JUnit4.848초·원래 pytest/driver exit0·
실패/오류/skip0·경고2다. 신규6은 효과 전 거절3·fork 전 pidfd API 상실2·기본 경로 비간섭1이다.
기존의 늦은 thread 생성, 현재성 상실, 원래 부모 mapping 정리 뒤 자식 생존/exit86,
부분 IPC/fork/wait/close 응답 유실·외부 PID/FD 거절·재시도 차단도 포함한다.
로컬 자기 fork/pipe/pidfd와 TEST mapping이며 실제 VMA/GPU/source-S1 수용이 아니다.
Ruff/format4파일·mypy2모듈·diff 검사 통과, 시험 전후4113파일 SHA가 같다.
전체 프로젝트 수집/실행0·DB 시험/새 PG0·과거151/303/270 합산0이다.

감사 `/tmp/gp-clone-preflight.eligNq48/audit-result.json`, SHA
`e804b6c1f8db2ef85caf7d84ac87049a7341649832db7134b99d23f397f5190f`는43참조로
원래 collection/phase/JUnit/terminal·실패·안정 소스·정적검사를 결속한다.
SQL001..064·uv.lock·보존35DB·원본11/동결45·역사 서명 Raw/Gap·Unknown/Credit을 변경하지 않았다.
이전 ARM891 후보는 **이 보정을 포함하지 않는 옛 고정 산출물**이며 재라벨/재조립/설치하지 않았다.

## 현재 장애와 다음 필수 작업

이번 실제 작업은 node metadata GET1개뿐이다. 같은 Spark UID·과거 reported boot·
Ready Unknown/마지막 heartbeat10:31:02Z를 다시 읽었다. 현장 복구 결과는 아직 없으며
GPU health·서비스/operand 원복은 미확인이다. reset 재시도·자동 reboot·라벨/서비스/DB 변경0이다.
reported boot나 API 성공을 실제 host 생존/원복으로 승격하지 않는다.

우선 현장 복구→실제 boot/driver/GPU·서비스/RKE2/스토리지/제품 확인→원래 세 라벨의
UID/RV CAS 원복과 operand Ready다. 이후 유효한 원래 실행창·적격 독립 증거/구체 위험 분리와
필요한 정확 산출물을 대조해 P1-O3/R2의 post-arm file birth/VMA/clone·같은 source/epoch/holder·
native seal/Raw/archive/headACK·재전송/current를 실제 수용한다. 완료 후보/단독 helper 검사를
반복하지 않는다. 적격 allocation/end/fence·LWS/GPU 비영 중앙 정산/다중노드→동일P2→
P3 복구·최종 전수/RC는 남는다. **첫 배포판 미완료**다.
