# 추적 가능한 getter에서 원래 client 저장소 수명으로

2026-10-24 · v0.829 후속 / schema064 · 기준 `521a954e`.
[검증](../evidence/rm-client-storage-carrier-2026-10-24.json) · [실제 notrace 거절](rm-client-retirement-perf-policy.md) · [현재 상태](status.md).

## 구현 범위와 계약

보호된 `serverAllocClient`/`serverFreeResourceTree`에 다시 장착하거나 kernel 보호를 해제하지 않았다. [기존 getter](../../packages/agent/src/gpu_platform_agent/rm_client_context_program.py)의 명시적 `storage_binding`만 추가하고 [새 bytecode 생성기](../../packages/agent/src/gpu_platform_agent/rm_client_storage_program.py)에서 같은 원래 client의 저장소 경계를 연결한다. **비장착 producer 후보**이며 소유 collector·공식 S1/profile·독립 physical backend는 아직 연결하지 않았다. 기본 getter4개는 기준점과 byte-for-byte 같고 기존39/후보42를0으로 보정하지 않는다.

새 birth는 별도 중복 getter probe가 아니라 **기존 선택된 name-return의 동일 callback 안**에서 발행한다. 기존 original task/incarnation·Root 요청·native ordinal/argument-copy generation·qualified getter caller·두 stored PID/OSInfo 전후 검사를 통과한 후에만 pointer 신원을 보유한다. Root 응답 전에 발행하므로 나중에 constructor가 실패해 즉시 저장소를 해제하는 경로도 버리지 않는다. Root 성공이나 실제 사용자/인증 출처를 새로 발명하지 않는다.

private HASH는 원래 client pointer→native ordinal/generation·birth ordinal·phase·원래 worker를 NOEXIST로 한 번만 보유한다. `os_free_mem`의 entry가 **이미 관측된 그 신원만** 선택하므로 다른 cgroup/worker에서도 처리할 수 있고, PID나 handle 값으로 원래 소유자를 추정하지 않는다. return은 원래 entry frame을 다시 검증하고 private phase CAS 후 public phase CAS를 수행한다. `os_free_mem`은 void이므로 return x0를 status/argument로 읽지 않으며, 이 경로에는 kernel-parameter read helper도 없다. 동일 native row의 ordinal/worker/publication 상태와 같은 scope/epoch/arm/admission도 유지한다.

| public row phase | 기록한 사실 | 기록하지 않은 사실 |
| --- | --- | --- |
|1 | qualified getter에서 원래 client 신원 저장 | Root/constructor 성공 |
|3 | 그 신원에 대한 OS 저장소 free entry | 전체 RM tree·모든 backing/ref 해제 |
|7 | 같은 entry의 OS free return | GSP 완료·GPU 반환·fence·Credit 정산 |

자기 map5개는 counter ARRAY32×1, sticky private claim HASH8→40×64, public ARRAY32×64, worker depth HASH8→8×128, depth frame HASH16→40×1024다. public8 u32는 phase/native ordinal/birth clock/free-entry clock/free-return clock/다른 worker 여부/예약0/예약0이며 pointer·원래 PID·parameter·client handle은 내보내지 않는다. counter4 u64는 birth/entry/return/clock이고 clock 상한192다. 최대64객체·중첩8의 한 관측 구간만 표현한다. 선택되지 않은 중첩에도 zero frame을 두어 inner return이 outer를 완료하지 못하게 한다. 누락·capacity·CAS/insert/delete 실패·current 상실은 원래 native error나 pending으로 보존하며 rollback/timeout/임의 삭제는 없다.

**현재 정상 주소 재사용도 보수적으로 거절하는 미완료 후보**다. free return 후에도 sticky claim을 지우거나 새 세대로 덮지 않는다. 이는 저장소 관측의 첫 결속 시험이지 최종 장기 관측 수용이 아니다. 다음 증분에서 양성 birth/free 근거에 한정한 세대 CAS·append-only 이력을 기존 관측 규칙으로 구현하고, 이전 frame이 새 세대를 완료하지 못하게 해야 한다. storage 수명과 RM resource/reference·firmware·physical 수명을 혼동해서 이를 생략하지 않는다.

## 실행한 로컬·실제 검증

최종 동일4256파일 SHA에서 **19전체파일647수집·647실행·647통과(신규53)**·1941phase·JUnit 합141.656초·pytest/driver exit0·실패/오류/skip0·기존 경고2다. 신규 시험은 다른 worker/cgroup·void return·Root 실패 전 cleanup·선택/비선택 중첩·두 원래 client의 중첩·잘못된 return worker·원래 identity 변화·fresh map 미채택·현재성 상실·주소 충돌·overflow·map 실패와 alias/금지 hook 거절을 다룬다. 기존 getter 및39/42/native/Root/VMA/context/close/S1 wire도 재실행했다. 초기34는 TEST VM의 `COUNTERS` 이름이 기존 file-counter와 충돌해20실패/14통과였고 신규 fixture 변수만 분리했다. 이후 예비34/83은 최종에 가산하지 않았다. Ruff/format3파일·mypy2모듈·diff의4검사도 통과했다.

현재 subject·cluster/system/product namespace UID·Spark node/helper UID·boot·Ready·spec/image/restart·exec 권한과 compiled/loaded module/build·config SHA를 전후 확인했다. 기존 map27/program14 **비장착 승인 범위 안에서** 실제 map12·program6(원래 getter4+새 free2)을 검사했다. native/task/file map과 Scope/callsite 상수는 **합성 verifier 입력**이다. 203/204/322/247/264/263명령 모두 BPF_PROG_LOAD 성공·자기 FD18 정리·원래 FD 집합 복귀이며 실제16명령/16 exit0다. 기존 public OS carrier3개는 정확한 `[nvidia]` ftrace 항목임을 확인했지만 perf/link/arm/표본·GPU/source/DB·설정/설치 효과는0이다. JIT 상태나 실제 인수/등록/수집 적격성으로 확대하지 않는다.

공개580.178.04 archive SHA `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`와 source4파일을 원래 archive bytes에 대조했다. [RmClient 생성/소멸](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/rmapi/client.c), [생성 코드](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/generated/g_client_nvoc.c), OS cleanup/deferred callback·RsServer 코드는 경로 선정 자료다. 선언 검증/과거 getter 적격성을 새 collector나 실제 사용자 GSP 수용으로 표시하지 않는다.

감사 `/tmp/gp-client-storage.C9KOMyDz/audit-result.json` SHA `c36dc9702ec6f4df9351379edce504302d123542046673e7ae18a84166c6a9f6`/64참조가 원래 실제 결과·전후 신원/소스 SHA·source/bytecode 대조·collection/phase/JUnit/exit·초기 실패를 결속한다. `/tmp`는 영구 외부 backup/RPO 수용이 아니다. SQL001..064·uv.lock·원본11·동결45·역사 Raw/Gap·35DB·Unknown/Credit/slot과 prefix3d7913d9/중앙9b591ea4를 보존했다. 새PG/중복 journal/회계기·공급/rollout·완료62/실패notrace4/reset 반복·전체 프로젝트 전수는0이다.

## 다음 필수 개발·시험

**P1-O3/R2:** 이 저장소 수명 producer의 정상 세대 재사용 CAS/불변 이력·실패/경쟁 시험을 보완한 뒤, 기존39를 소유하는 collector 안에 getter publisher와 free2를 같은 map ID/owner/current/seal/read-once로 연결한다. 새 actual 범위/효과를 기존 승인과 대조해 비활성 link/miss/부분 실패/자기 정리를 수용한다. 예전 notrace4나62 반복·옛 Raw 덧붙이기·불가능한 frame0 채움·독립41/42 결과의 사후 join은 없다. 원래39와 새 저장소 관측의 명시 계약을 구분하고 이전 full-tree flags/status 관측을 확보한 것처럼 표시하지 않는다.

이후 **같은 실제 사용자/source/epoch/holder**의 source/S1/Raw COMMIT/archive/headACK/유실·재전송/재시작/current와 target deferred free/GSP·독립 allocation/backing/공유·위임/FD-VMA/end/fence를 수용해야 한다. 기존 중앙 비영 usage/release/원장/Credit·지원 다중노드/진척/ETA/stop/drain→동일P2 공식 offline/TLS/분리 역할/API·CLI·worker 사용자여정/복구→P3 지원 범위·동시/in-flight·민감 공동 복구/RPO-RTO·안정 소스 최종전수/RC도 필수 잔여다. 404/Pod 종료/누락/timeout/fixture/서명/ACK/void return·새 source로 과거 Gap/Unknown을 보정하지 않는다. **첫 배포판 미완료**다.
