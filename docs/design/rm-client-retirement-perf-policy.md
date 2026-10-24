# 실제 perf 등록 거절과 notrace 정책 보정

2026-10-24 · v0.829 후속 / schema064 · 기준 `121f236e`.
[검증](../evidence/rm-client-retirement-perf-policy-2026-10-24.json) · [직전 ARM/비장착 검증](rm-client-retirement-arm-qualification.md) · [현재 상태](status.md).

## 실제로 확인한 결과

같은 Rancher subject·cluster/system/product namespace UID·Spark node/helper UID·boot·Ready·helper spec/image/restart·현재 exec 권한을 전후 확인했다. 대상은 기존 Spark580.178.04/kernel7.0.0-1019-nvidia와 같은 helper이며 새 대상/RBAC/자격 목적지/설치/서비스/노드 설정 변경은 없다. 기존 격리 개발·host observer 승인과 새 public 두 함수의 entry/return4지점 효과를 대조했다. 비활성이라도 커널 trap/return-probe 부하가 생길 수 있으므로45초 상한·자기 FD 정리·중단 조건을 고정했고, 완료62지점은 반복하지 않았다.

| 단계 | 실제 결과 | 수용하지 않은 것 |
| --- | --- | --- |
| 새4지점 비활성 등록 시도 | 자기 map9·첫 `birth-return` program1 적재 뒤 `perf_event_open` EINVAL22로 즉시 중단 | 나머지3 program 적재·perf/link4·miss·JIT·실제 표본 |
| 정리·현재성 |0.177초·소유 FD10개 정리·원래 FD 집합/UID/boot 복귀·두 함수 잔존 probe0 | GPU 반환·fence·client 퇴역·회계 |
| 읽기 전용 원인 확인 | pinned config의 DYNAMIC_FTRACE=y/ON_NOTRACE=n·정확한 notrace 거절 메시지1 | RBAC 부족·노드 꺼짐·GPU 모델 불가라는 추정 |
| 보정된 제품 사전조건 | 같은 helper 메모리에서7함수를 실행해 `RMClientPerfNotraceProtected`로 BPF 생성 전 거절 | 새 코드 설치·공식 source/S1/profile 활성화 |

이번9개 map은 자기 **합성 zero native3+새6**이며 사용자 원래 실행의 map이 아니다. BPF update/arm 경로는 없고 원래 stamp/epoch를 넣지 않았다. parameter read·native admission 전에 빠져나오는 네 프로그램의 guard도 별도 VM 시험8개로 확인했다. GPU FD/open/ioctl·source/키·S1/Raw/archive/headACK·DB/Unknown/Credit/slot·설치/rollout은 변경하지 않았다. 실제 link가0이므로 실제 miss0이나66link 수용으로 표시하지 않는다.

## 앞 판단에서 빠졌던 조건과 구현

직전의 일반 core-kprobe 설명만으로 이 perf 경로의 ftrace 목록 제한을 제거한 판단은 **커널별 perf notrace 보호를 빠뜨렸다**. [Linux 구현](https://github.com/torvalds/linux/blob/master/kernel/trace/trace_kprobe.c)은 해당 설정 조합에서 notrace 함수를 거절하며, [Kconfig](https://github.com/torvalds/linux/blob/master/kernel/trace/Kconfig)는 보호 해제를 디버깅용 위험 옵션으로 설명한다. 실제 kernel log도 같은 거절을 확인했으므로 단순히 심볼 존재·blacklist 제외·BPF 적재 성공으로 넘어갈 수 없다. 일반 core-kprobe와 perf-event 조건이 다르다는 설명을 이 실제 환경의 등록 가능성으로 확대했던 부분을 바로잡았다.

[제품 ABI 모듈](../../packages/agent/src/gpu_platform_agent/rm_client_retirement_abi.py)에 현재 kernel config SHA `2f1e5c968baa001a34c47bf95dcf2b0b83e0cc93228c809637ef8035c5f50e23`를 고정했다. 기존 bounded/no-follow/단일 FD/hash/전후 metadata 검증으로 config를 읽고 두 정책 항목의 누락·중복·모호한 값을 거절한다. 보호가 켜졌으면 두 함수 모두 정확한 유일 `[nvidia]` ftrace 항목이어야 한다. 이후 기존 private symbol/blacklist/current 검사는 유지한다. 제품 전체39 부모가 생성/장착되기 전에도 같은 사전조건으로 중단하는 것을 시험했다. 주소/offset fallback·다른 함수 자동 선택·커널 설정 쓰기·직접 register_kprobe 우회는 없다. 다른 기존 profile은 변경하지 않았다.

현재 이 두 함수의 collector42는 **이 kernel/perf 경로에서 사용할 수 없는 미수용 후보**다. 원래 ARM C16·비장착 verifier4 결과는 당시 범위의 유효한 증거지만 등록 성공이나 현재 source 수용으로 승격하지 않는다. 원래 prefix3d7913d9/중앙9b591ea4는 그대로이며 보정이 배포됐다고 표시하지 않는다.

## 로컬 시험·감사·보존

최종 동일4252파일 SHA에서 **17전체파일558수집·558실행·558통과(신규26)**·1674phase·JUnit 합129.607초·원래 pytest/driver exit0·실패/오류/skip0·기존 경고2다. 새26은 policy17/전체 부모 이전 거절1/비활성 guard8이다. 기존 실패·경쟁·fork/thread·read-once·원래39/진단42·bytecode·S1 wire 시험도 포함했다. Ruff check/format4파일·mypy1모듈·diff의4검사가 통과했다. 예비8/202/203이나 과거532를 합산하지 않았고 전체 프로젝트 전수는 실행하지 않았다.

실제 기록은90명령/89 exit0/1 exit1이다. 첫 read-only 원인 helper가 결과를 반환하기 전에 실패한 기록을 남겼고, 누락 config 항목을 별도로 표기하는 보조 검사로 이후 결과를 얻었다. 등록 driver의 exit0은 **등록 실패·자기 정리 결과를 반환했다는 뜻**이며 등록 성공이 아니다. 감사 `/tmp/gp-client-links.frCswYAZ/audit-result.json` SHA `8636631ae85b406b3a5f152b26e55839f132cb49b9cf7d044ce90678d512e5b0`/146참조가 원래 결과/실패/현재성/collection/phase/JUnit/exit/전후 SHA를 결속한다. `/tmp`를 영구 외부 backup/RPO로 수용하지 않는다. SQL001..064·uv.lock·원본11·동결45·역사 Raw/Gap·35DB는 보존했고 새PG/중복 회계기는0이다.

## 다음 필수 개발·시험

**P1-O3/R2:** 동일한 notrace4 등록은 반복하지 않는다. 읽기 전용 대조에서 가까운 RM 함수6개도 ftrace 부적격이었고, 기존 `nvidia_close_callback`·`os_alloc_mem`·`os_free_mem`·`os_mem_copy`·`os_get_system_time`·`os_get_current_process`·`os_get_current_process_name`7곳은 정확한 `[nvidia]` 항목이었다. 이는 후보 선정 자료일 뿐 추가 장착·수명 완료 증거가 아니다. 다음은 이미 추적 가능한 이 OS carrier와 해시 고정 공개/compiled callsite에서 **원래 client 생성 신원→다른 지연 worker의 target free/GSP**를 같은 generation으로 증명할 수 있는 계약·producer·실패/경쟁/재사용/누락 시험이다. 단순 PID/handle join·close callback 완료로 대체하지 않고, 등가 증거를 확보하지 못한 부분은 미완료로 유지한다. kernel/driver 재빌드·보호 해제·reset을 자동 진행하지 않는다.

원래39를 버리거나 불가능한 새3을0으로 채운42를 발행하지 않는다. 적격 producer 뒤 **같은 실제 사용자/source/epoch/holder**의 공식 source/S1/Raw COMMIT/archive/headACK/유실·재전송/재시작/current·독립 allocation/backing/공유/위임/FD-VMA/end/fence·기존 중앙 비영 usage/release/원장/Credit 정산·지원 다중노드/진척/ETA/stop/drain을 수용해야 한다. 이후 동일P2 공식 offline/TLS/분리 역할/API·CLI·worker 사용자여정/복구→P3 지원 범위·동시/in-flight·민감 공동 복구/RPO-RTO·안정 소스 최종전수/RC도 필수다. 404/Pod 종료/누락/timeout/fixture/서명/ACK/호출0·새 source로 과거 Gap/Unknown/Credit/slot을 보정하지 않는다. **첫 배포판 미완료**다.
