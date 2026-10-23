# 같은 원래 S1의 Root·task·private file·native reference 연결

2026-10-23 KST · 기준 `40fc9ce` · v0.829 후속 · schema064. [검증](../evidence/original-root-lineage-2026-10-23.json).

P1-O3/R2-A의 공개 wrapper 증거 경로를 보완했다. 직전 세 미지원 census hook을 다시 시도하지 않고, 이미 수집하는 **한 원래 ROOT_FREE Raw** 안의 관측을 연결한다. 새 hook/수집기·wire profile·API·SQL·회계기·제품 gate는 없다. 기존 pilot 보존/위험 분리 새 수용 방향 승인은 유지하며 다시 묻지 않는다. **GB10 물리 반환 backend와 첫 배포판은 미완료**다.

## 구현과 관측의 의미

[기존 decoder](../../packages/agent/src/gpu_platform_agent/rm_root_free_decode.py)의 `RootObservation.lineage`에 불변 `RootLineage`/`FileLineage`를 추가했다. 기존 context/private-file/policy replay의 **원래 capture epoch와 native invocation/task/private generation**만 사용한다. 생성 task의 start_boottime, source NVFP와 실제 저장된 OS-info의 private birth task, native client interval과 관측 reference/퇴역 미관측 목록을 보존한다. PID·숫자 handle·다른 batch·후속 스냅샷·시간 근접성으로 결합하지 않는다.

같은 Root에서 source와 stored OS-info가 같은 private generation이면 같은 파생 노드를 재사용한다. 다른 file은 같은 task/PID에서 만들어졌어도 합치지 않는다. 관측되지 않은 OS-info birth는 `None`으로 남기며 source/PID로 채우지 않는다. 초기 wake 발신자 관측 체인은 상한 내에서 따라가되 **실제 부모 프로세스나 Unix FD 상속/위임 전체를 증명하는 것으로 해석하지 않는다.**

native client/reference interval, private cleanup, close/Free 응답은 서로 다른 관측이다. 각 clock domain을 비교·통합하지 않는다. 합성 원문에서 다음 두 경우를 그대로 구별한다.

| 관측 사례 | native client | private file cleanup | 매칭/소비된 Root Free 응답 |
| --- | --- | --- | --- |
| 원래 close-bound 응답 | 퇴역 미관측 | 반환 관측 | 성공 관측 |
| 명시 native Free, Unix close 없음 | native 반환 관측 | 반환 미관측 | 미관측 |

어느 행도 물리 반환이 아니다. 빈 관측 reference 목록/퇴역 미관측 목록도 전체 reference 부재/완결을 뜻하지 않는다. 원래 unresolved 이유를 지우지 않는다. process birth/전체 Unix FD 수명/firmware 완료/physical/accounting 권위는 파생 뷰에서도 생성 인수로 올릴 수 없는 false다.

## 기존 생산 경로 연결과 경계

기존 `OriginalRMHistoryCapture.retain`이 같은 Raw COMMIT 뒤 이 decoder를 호출하므로 새 뷰는 `last_root_free`에서 제공된다. 원래 `_dispatch_scope` 현재성 재검사·CAS·불확실 COMMIT의 원문 재사용·Gap/정리·키 없는 재시작·archive/head/ACK는 그대로다. 파생 뷰는 journal의 새 사실/서명으로 저장하지 않는다. 원래 raw/frame/signature/timestamp/전송 조각 크기·해시를 바꾸거나 새 mode로 재해석하지 않는다.

S1 생산 경로와 local API/archive 양쪽 설치 모드 시험에서 새 lineage를 확인하면서 원래 Raw/서명·ACK·비영 Credit/예약 보존을 회귀했다. 여기서 GPU/kernel/OCI/source 입력은 **합성**이며 DB/mTLS/API/archive와 새 decoder process는 실제 로컬 실행이다. 이 시험이 실제 pilot source/GPU 수용은 아니다. 새 wheel/image/설치/제품 전환·실제 cluster/host/DB/Unknown/원문 반출은0이다. 기존 pilot DB149지문/Unknown180을 이번에 재조회했다고 표시하지 않는다.

## 시험·실패 보존·다음 개발/시험

고정 source4038에서 관련7파일 **124수집/124실행/124통과**(신규18/기존106)·372phase·JUnit893.263초·실패/오류/skip0·경고4(기존 Starlette2/멀티스레드 fork2)다. 원래 pytest/driver exit0·소스 전후 일치·새 /tmp PostgreSQL fixture teardown 성공/pidfile0·전체 프로젝트 수집/실행0이다. Ruff/format·mypy1모듈과 문서 검사를 수행한다. 보존35DB·SQL001..064·uv.lock·원본11/동결 자료·역사적 원문은 수정하지 않는다.

신규18은 같은/다른 task·최초 wake 발신자 양방향 체인·동일 TGID의 다른 thread·같은 task의 다른 file·OS-info unknown·native Free/Unix close의 분리·capture epoch 분리·잘못된 birth/체인·권위 인수 거절과 실제 새 process의 같은 원문 재해석이다. 기존 S1/전송/해석 회귀에는 CAS/holder 상실·불확실 read/COMMIT·fork/현재 권한·동시 중복·ACK 유실·부분/순서 역전·철회·archive/keyless restart·Credit 보존이 포함된다. GPU 물리 증거를 합성 시험으로 대체하지 않는다.

최초 후보는35수집/34통과/1기대값 실패였다. Unix close가 없더라도 해당 합성 원문에는 명시 native Free가 들어 있어 interval이 `(2, 8)`이었다. 올바르게 분리한 제품 decoder를 약화시키지 않고 시험 기대값을 고쳤다. 원래 실패 기록은 보존하고 최종124에 합산하지 않았다. 감사 `/tmp/gp-root-lineage-final.k33nYbsf/audit-result.json` SHA `e963d1f5dab3ea2a4bb5a5290625175202847f47e1eeee858cd39dbfdee0153a`·raw1689/최초5 참조·직전1478/도구161 보존이다.

**다음 P1-O3/R2-A:** 기존 원래 pidfd/process cut의 `UserView`에 이 Root 관측을 **동일 decoded Raw/lineage 객체·cut 이후 invocation**으로 선별 연결한다. cut 이전/helper Root·다른 batch/capture·동일 PID·상실한 원래 holder를 채택하지 않는 시험을 함께 수행한다. 이어 client/객체/backing·전체 FD/VMA·GSP completion/독립 end/fence의 미완료 조건과 승인된 새 대상의 물리/제어/예산 분리를 닫는다. 같은 공식 source/S1/current·내구 Raw/archive/headACK→동일 실제 사용자 GPU/LWS 비영 중앙 정산·지원 다중노드/P2 live→고정 P3 운영 공동 복구/동시·in-flight·최종 전체 회귀/runbook/RC 순서를 유지한다. 새 tenant/SQL/과거 Gap 소급 증명·미지원 hook/ALL/서비스 중지 재시도는 하지 않는다.
