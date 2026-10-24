# 양성 저장소 수명에 한정한 세대 CAS와 불변 이력

2026-10-24 · v0.829 후속 / schema064 · 기준 `f33a5789`.
[검증](../evidence/rm-client-storage-generations-2026-10-24.json) · [앞 producer](rm-client-storage-carrier.md) · [현재 상태](status.md).

## 계약·구현

[저장소 producer](../../packages/agent/src/gpu_platform_agent/rm_client_storage_program.py)의 “같은 주소는 영구 거절” 제한을 양성 근거 기반 세대 전환으로 보완했다. **원래 getter의 새 birth + 이전 저장소 free-return 기록 + 현재성 + 정확한 이전 세대 CAS**가 모두 필요하다. timeout·없음·Pod 종료·PID/handle 일치·새 source로 세대를 승계하지 않는다. 이 변경은 저장소 관측의 정상 재사용을 허용하는 것이며, RM reference/GSP/물리 반환이나 회계 완료를 허용하지 않는다.

현재 master HASH는 pointer→`(birth ordinal << 2) | phase`의8byte token만 보유한다. private immutable ARRAY48×64에는 pointer/native ordinal/원래 argument-copy generation/원래 worker/이전 token/이번 birth token을 한 번 기록한다. 기존 public ARRAY32×64에는 pointer 없이 native ordinal·세 interval clock·다른 worker 여부·**이전 birth ordinal**을 남긴다. predecessor는 이번 ordinal보다 작아야 하며 같은 주소 재사용에서도 예전 private/public 행은 수정하지 않는다. 새 이력은 기존 observer의 자기 map일 뿐 새 durable journal·중앙 권위·회계기가 아니다.

| 단계 | master phase | public phase | 다음 birth |
| --- | --- | --- | --- |
| 원래 getter에서 birth |1 |1 | 거절 |
| 같은 entry의 free 진행 중 |2 |3 | 거절 |
| 같은 generation의 void free-return 기록 |3 |7 | 기존 행·현재성·CAS 재검사 후 가능 |

public free-return을 먼저 기록한 뒤 master를 phase3으로 전환한다. 새 birth는 이전 master3만 보고 진행하지 않고, 같은 pointer의 immutable birth token·원래 native ordinal·public phase7/return clock을 확인한다. 이전 native error/Gap은 재사용 허가가 아니다. 생성 경쟁의 패자는 경쟁자의 master를 덮거나 되돌리지 않으며 예약된 미완료 행/원래 error를 보존한다. free-return도 저장한 원래 entry generation 전체를 비교하므로 오래된 frame이 새 세대를 완료할 수 없다. administrative frame 정리가 실패하면 native error가 남으며 이후의 양성 이력처럼 승격하지 않는다.

관측된 live 세대가 없는 주소의 free는 선택하지 않는다. 이는 두 번째 완료를 발행하거나 새 소유자를 채택하는 동작이 아니다. master key 삭제·BPF_ANY·eviction·실패 rollback은 없다. 불변 history 하나가 추가돼 자기 map은6개이며 기존 depth/frame·64 birth/clock192 상한은 유지한다. getter opt-in binding은 명시4 FD, free producer는 명시6 FD다. 앞의 미등록 후보 map ABI를 자동 호환/승격하지 않았고, 기존 기본 getter4개는 byte-for-byte 같다. 아직 collector/공식 source/S1/새 frame mode에는 연결하지 않았다.

## 실제로 실행한 검증

최종 동일4259파일 SHA에서 **20전체파일675수집·675실행·675통과(신규28)**·2025phase·JUnit 합138.314초·원래 pytest/driver exit0·실패/오류/skip0·기존 경고2다. [신규 시험](../../tests/test_rm_client_storage_reuse.py)은2/3/8/64세대 정상 재사용·실패한 Root 응답 보존·진행 중/누락 return 거절·오래된 이력 훼손·이전 Gap/정리 실패·CAS 경쟁·old saved return의 새 세대 완료 거절·current 상실·ABI alias를 다룬다. 기존53개 producer 시험의 private map ABI와 “live 세대 없음” 기대도 새 계약에 맞췄다. 예비53/81은 최종에 가산하지 않았다. 별도 TEST driver에서도 birth ordinal2와 중간 native 호출이 있는 original native ordinal3을 구분했으며 이1건을 pytest 통과 수에 더하지 않았다. 실제 센서 재시작·커널 병렬 실행 증거는 아니다. Ruff/format4파일·mypy2모듈·diff의4검사도 통과했다.

같은 subject·cluster/system/product namespace UID·Spark node/helper UID·boot·Ready·spec/image/restart·exec 권한·compiled/loaded build와 config SHA를 전후 확인했다. 기존 **비장착 map27/program14 승인 범위 안에서**, 같은 Spark에서 map13/program6을 실제 verifier 검사했다. 203/204/467/247/316/294명령 모두 BPF_PROG_LOAD 성공·자기 FD19 정리·원래 FD 집합 복귀이며 실제16명령/16 exit0다. native/task/file/Scope/callsite 상수는 합성 입력이므로 실제 실행 신원·allocation 권위가 아니다. perf/link/arm/표본·GPU/source/DB·설정/설치 변경은0이며 JIT/실제 장착/인수 수용으로 확대하지 않는다. 기존 getter 기본4 bytes·실제 적재 입력과 현재 생성 결과·원래 공개 archive SHA/source4파일도 대조했다.

감사 `/tmp/gp-storage-reuse.LkSzrQIw/audit-result.json` SHA `be4845e56c4d4071e0e34231740f722530d3e8f4ce62508de657112f51f381b0`/55참조가 원래 실제 결과·전후 신원/소스 SHA·bytecode/source 대조·collection/phase/JUnit/exit를 결속한다. `/tmp`는 영구 외부 backup/RPO 수용이 아니다. SQL001..064·uv.lock·원본11·동결45·역사 Raw/Gap·35DB·Unknown/Credit/slot·prefix3d7913d9/중앙9b591ea4는 보존했다. 새PG/새 회계기·공급/rollout·완료62/실패notrace4/reset 반복·전체 프로젝트 전수는0이다.

## 다음 필수 개발·시험

**P1-O3/R2:** 이6-map producer를 원래39의 같은 owner/map ID/current/admission/seal/read-once 수집기에 연결한다. getter의 opt-in4 FD와 free2를 생성·부분 실패·역순 자기 정리·fork/thread·재시작/현재성 시험으로 묶고, public predecessor/interval과 원래 Root의 같은 parse를 검증하는 **새 명시 frame 계약**을 정의한다. 기존39/미등록42를 버리거나0으로 채우지 않으며, 옛 Raw를 덧붙이거나 두 capture를 사후 join하지 않는다. 이어 현재 범위/영향을 기존 승인과 대조해 새 actual 비활성 link/miss/정리를 수용한다. 양성 storage 세대 전환을 RM tree flags/status·모든 native reference·GSP 완료로 바꾸지 않는다.

그 다음 **같은 실제 사용자/source/epoch/holder**의 source/S1/Raw COMMIT/archive/headACK/응답 유실·재전송/재시작/current·target deferred GSP·독립 allocation/backing/공유/위임/FD-VMA/end/fence·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드/진척/ETA/stop/drain을 수용해야 한다. 동일P2 공식 offline/TLS/분리 역할/API·CLI·worker 사용자여정/복구→P3 지원 범위·동시/in-flight·민감 공동 복구/RPO-RTO·안정 소스 최종전수/RC도 필수 잔여다. **첫 배포판 미완료**이며 Unknown/옛 Gap 우회는 없다.
