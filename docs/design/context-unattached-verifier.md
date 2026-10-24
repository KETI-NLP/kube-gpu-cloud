# 생성 문맥 verifier의 명시 계획·실패·소유 정리

2026-10-24 · v0.829 / schema064 · 기준 cda893c3.
[검증](../evidence/context-unattached-verifier-2026-10-24.json).

후속 [보정 ARM 설치](context-cfg-arm-inactive-install.md)·[중앙4개 전환](context-cfg-central-runtime-rollout.md)은 완료했다.
후속 [실행창 전 실제읽기·추가4지점 영향](context-unarmed62-preflight.md)에 이어 직접 응답을 받아
[실제62link 단회 비활성 검증](context-unarmed62-actual.md)도 수용했다. 같은897/209b6e2e와
새완료parent를 사용하며 arm/표본/source·물리/정산 권위는 별도다.
아래 보정 뒤 공급 준비·당시 승인 대기는 각 시점의 이력이다.

## 후속 현재 — 도달 불가 점프 보정과 실제14개 수락

[보정 검증](../evidence/context-verifier-cfg-correction-2026-10-24.json) · 기준83e91025/4203 SHA.
생산 `rm_mapping_context_program.instructions`의 resolver 분기 끝에 있던 무조건 exit 점프와
공통 epilogue의 무조건 exit 점프가 연속 생성됐다. 두 번째 명령은 어떤 CFG 경로에서도
도달할 수 없었다. 과거 실제 packet의 RETURN SHA7ec5fd29/300명령은289번,
ENTRY SHA3eb8ecf0/218명령은207번이 도달 불가임을 정확 바이트 재구성으로 확인했다.
[Linux verifier 문서](https://docs.kernel.org/bpf/verifier.html)는 CFG 검사에서
도달 불가 명령을 거절한다고 설명한다. kernel 로그로 이전 errno의 문구를 읽은 것은 아니며,
아래 통제된 최소 변경과 같은 Spark의 실제 수락으로 해당 거절의 해소를 확인했다.

제품 보정은 resolver 분기 끝 점프 한 줄 제거뿐이다. 두 resolver는299/217명령이 되고
공통 exit·오류/native seal/current/CAS·관측 실패 이력은 유지한다. 다른12개 program은
이전 실제 수락 입력과 바이트 동일하며 27개 map shape·6/10 plan 골든도 같다.
`runtime_vma_verifier_probe.py`·loader/권한/정리/wrapper는 변경하지 않았다.
모든6/10/14 plan의 명령 경계/도달성30사례·과거 두 정확 SHA와 도달 불가 재현2·
12개 바이트 보존1·잘못된 분기/LDIMM64 후반/종료 부재 거절3을 신규36사례로 추가했다.

안정된4203 SHA의7전체파일 **323수집/323실행/323통과**·969phase·원래pytest/driver exit0·
JUnit13.488초/경고2다. 기존 모든 map/load 실패·현재성/변조·동시/독립 backend·cold
재시작 거절·생산 capture/합성 VM도 같은 실행에 포함했다. Ruff/check·format2파일,
mypy1모듈·diff 총4명령 통과·전체프로젝트전수/새PG/SQLite0·과거287 합산0이다.

새 packet은91042byte/SHA `8b9b82e71b49260c5975b6a67b042f5749de83feaa068371bc539a38edb7b20e`,
plan SHA `4cf62d2a6f210a3268654b01f58555554c96e95a6bd6fbc2f8373f92a06b6d63`다.
기존91074byte packet과 달라진 것은 두 resolver 계획의 bytecode/해시이며 코드 본문·wrapper는
같다. 승인된27map/14비장착·최대FD41·UAPI0/5/15·기존 helper·자기FD 정리 범위와
대조한 뒤 새current/UID/boot/parent/Secret/core5 guard로 보정 packet을 단회 실행했다.
원래 실패 packet을 자동 재시도하거나 다른 대상/권한으로 우회하지 않았다.

**실제27개 map create/info·14개 program load 모두 수락**했고 failure=null이다.
모든 자기 FD 역순 close·원래집합4→4, 같은 Spark UID/boot1c87abbf/helper UID/restart3·
core5 UID/spec/Ready·완료parent eb9bc8be/reader·공용Secret 메모리 일치를 전후 확인했다.
사전29·실행/사후30의59명령exit0이며 원래 driver2개exit0이다. 장착/arm/update/pin·
VMA표본·GPU호출·host설치/서비스/노드·DB·source365/키/원문 변경0이다.
추가64KiB verifier 로그 기능은 구현 검토 중 이 최소 원인을 찾아 **채택/원격 실행하지 않았다**.

감사 `/tmp/gp-context-cfg.XoXDHMBG/audit-result.json` SHA
`9b9f8b4f029d1f9a4c86a135c7142fae44e5c54b5f52a49264b8de2f5835e29d`/100참조는
원래 실패 감사/94참조 보존과 새 source/phase/JUnit/current/packet/terminal을 결속한다.
이 일회83e91025 guard는 문서 커밋 뒤 재생하지 않는다.

다음은 변경 제품1모듈을 담은 정확 offline/ARM·중앙 공급물 준비·검증/현재 영향 대조·공식
공급 수용이다. 기존0fabe6c6/중앙3912a4e0에는 이 보정이 아직 없다. 그 뒤 같은 실제
source/S1/Raw/archive/headACK·유실/재전송/재시작/current와 적격 독립 allocation/backing/
공유·위임/deferred/GSP/end/fence·비영GPU 중앙정산/다중노드→동일P2/P3·최종회귀/RC다.
비장착 수락을 장착 권한·실제 source나 물리 반환/fence·정산으로 승격하지 않으며
SQL001..064/lock/원본11/동결45·보존35DB·역사Raw/Gap·Unknown/Credit/slot을 보존한다.
첫 배포판은 미완료다. 아래 거절·추가 진단 계획은 보정 전의 이력이다.

## 후속 이력 — 직접 승인 후 단회 실제 거절·소유 정리

[실제 결과](../evidence/context-verifier-actual-2026-10-24.json)는 사용자 메시지
“Spark map 27개·프로그램 14개 비장착 검증 범위 승인할테니까 제발 계속 진행해줘...”를
받아 새7950576b/4201 SHA·현재 권한/UID/boot/parent guard에서 수행한 검증이다.
기존 공개91074byte/SHA b24267a731bf3319470e96d034999f6b917627da9079efcaea55a3e8e38f6919를
바이트 그대로 사용했다. 과거 거절·미수신 기록은 아래 이력이며 현재 승인 차단으로 반복하지 않는다.

실제 Spark kernel은27개 map create/info와 다음12개 비장착 load를 수락했다:
mmap/close/open/dup/free/setter 각각 RETURN·ENTRY다. **13번째 `resolver:return`의
program-load는 EINVAL(22)**이며 즉시 중단해 `resolver:entry`는 시도하지 않았다.
전체 qualification은 false다. errno 외 kernel verifier 로그는 수집하지 않았으므로 원인은
미확정이며 bytecode·ABI·권한·driver 등 특정 원인이나 해결책을 이 결과만으로 단정하지 않는다.

모든 자기 FD를 역순 close했고 wrapper가 원래FD집합4→4 동일을 확인했다.
새 current guard 전후 Spark UID/boot1c87abbf·helper UID/restart3/기존privileged/ROhost·
제품5개 UID/spec/Ready·완료parent eb9bc8be·reader와 공용Secret 메모리 일치를 보존했다.
Secret 응답/자격은 로그에 저장하지 않았다. 기록59명령exit0(사전29·실행/사후30)은
검증 수행/정리 성공이지 거절된 프로그램의 수락으로 해석하지 않는다.
장착/arm/update/pin·VMA표본·GPU호출·설치/서비스/노드/DB·source365키/원문 변경0이다.

같은4201 SHA의6전체파일 **287수집/287실행/287통과**·861phase·원래pytest/driver exit0·
JUnit13.777초/경고2를 확인했다. 이전287·324와 합산하지 않으며 전체프로젝트전수/새PG/SQLite0이다.
기존 생성 코드·계약을 재검사했지만 errno만으로 원인이 확정되지 않아 추측에 의한 제품 보정은
하지 않았다. 실제 입력과 로컬 시험의 source 전후 일치를 감사94참조로 고정했다:
`/tmp/gp-context-actual.47aVu5CB/audit-result.json`, SHA
`8ea16949d793498bf44afd28aa731038e461c8cdbcf4c393e3b0b922791c7ebb`.

다음 개발·시험은 verifier 원문/주소를 내보내지 않는 bounded 메모리 진단의 계약/로컬 시험,
원인에 근거한 `resolver:return` 최소 보정·실패/경쟁/재시작 회귀와 새 정확 packet/current
비장착 검증이다. 변경 packet의 SHA/영향은 기존 고정 승인과 구분해 대조한다. 실패 packet의
자동 재시도·장착·GPU reset/driver 교체·완료 설치/CAS 반복으로 우회하지 않는다.
그 뒤에도 P1-O3/R2 적격 독립 backing/end/fence·같은 실제 source/S1/Raw/headACK/
비영GPU 정산/다중노드→동일P2/P3·최종회귀/RC는 계속 필수이며 첫 배포판은 미완료다.

## 후속 이력 — 실행 승인 대기와 새 현재성 검사

[새 읽기 전용 증거](../evidence/context-verifier-current-preflight-2026-10-24.json)는
최신 중앙 전환 뒤 e9f5b934/4200 SHA에서 Spark 신원·reader/core5 조회27개와
새 완료 parent/공용 Secret 메모리 비교·원래 중앙4개 영수증 조회39개, 총66개 exit0을 기록한다.
고정 공개 코드91074byte/SHA b24267a731bf3319470e96d034999f6b917627da9079efcaea55a3e8e38f6919의
로컬 compile·바이트 일치만 확인했다. 이번 새 pytest/원격 BPF/map/program 생성은0이다.
과거287통과를 새 시험 결과로 합산하지 않는다.

별도27map/14비장착 program·자기FD41개 정리 범위의 직접 사용자 승인 응답은 아직 없다.
최근 중앙 전환 턴→새 사전 검사 턴→재검토 턴에도 같은 조건이 이어졌으며,
자동 목표 계속 메시지를 승인으로 해석하거나 다른 설치/helper로 우회하지 않는다.
현재 승인 범위에서 새 필수 구현 공백을 확인하지 못했으므로, 완료한 공급/CAS·같은 사전 검사를
진행 실적으로 반복하지 않고 외부 승인 차단으로 기록한다. 기술적으로 가능한 모든 backend를
소진했다거나 승인만으로 첫 배포판이 완성된다는 뜻은 아니다.

승인 후에는 같은 packet·목적지·효과 범위에 새 HEAD/current guard를 묶어 단회 검증한다.
이 문서 갱신으로 HEAD가 바뀌면 /tmp/gp-context-current.3ujqKVwh의 일회 guard를 재생하지 않는다.
성공해도 attach/arm/source 권위 승인이 아니며 P1 독립 backing/end/fence·같은 실제
source/S1/Raw/headACK/GPU 정산·다중노드와 동일P2/P3·최종 회귀/RC는 계속 미완료다.

아래 최초 현재성/승인 대기 기록은 당시 이력이다.

## 구현

기존 `scripts/runtime_vma_verifier_probe.py`에 `joint=True, mapping_context=True`를
명시한 전용 profile `unattached-production-vma-context-verifier/v1`을 추가했다.
기존6/10-program plan SHA는 각각15f0e92c/ab74b7e2로 그대로다. False 기본값을 유지하고
context만 켜서 joint로 자동 승격하거나 bool 아닌 값을 받아들이지 않는다.

새 plan은 **27개 map·14개 프로그램**이다. 원래 joint18 map에서 mmap thread를56byte로
선택하고 context4 map, 원래 task incarnation2 map, typed resource3 map을 더한다.
실제 생산 `_VMATrace.instructions`의 각 bytecode와 동일한지 검증한다. 다른8개 joint
프로그램은 그대로이고 mmap2개만 context 선택을 추가한다. 세대/task/file/native map은
각각 별도 symbol이며 pseudo-map-FD immediate만 소유 FD로 재배치한다.

기존 qualifier의 전체 사전 검증·고정 snapshot·현재성·소유 정리를 재사용한다.
UAPI는 map create(0), program load(5), info(15)뿐이다. map 갱신·attach/perf/link·pin·
arm·GPU 호출·host 파일/서비스/설치·source/key·DB/Unknown을 변경하지 않는다.
프로그램은 비장착이며 합성 scope는 실제 source/S1/allocation/fence 권위가 아니다.
임시 FD41개, map value 용량359944byte를 명시하되 kernel/JIT/CPU 부가 비용은 미측정이다.

## 로컬 시험

안정된 소스4176 SHA의6전체파일 **287수집/287실행/287통과**(신규75)·861phase·
원래session45163/PID4035357·pytest/driver exit0/JUnit47.240초/경고2다.
모든27 map 실패·14 load 실패, 현재성 상실, 전체 plan/원래 task/resource shape 변조,
효과 중 caller 변조·snapshot 보존, 동시2/4독자의 독립 backend/결과, cold subprocess의
과거 qualification 채택 거절과 기존 plan 골든·생산 bytecode/capture를 검증했다.
Ruff/format2파일·mypy1모듈·diff 통과·전체프로젝트전수/PG/SQLite0이다.

예비190/중간287과 직전473을 합산하지 않는다. 최초 타입 검사에서 star tuple의 인자 수
추론 오류1건이 있었고, 같은4개 인자를 명시해 해결한 뒤 최종287을 다시 실행했다.
이 보정은 권한/ABI/현재성/메모리 shape 검사를 완화하지 않았다.
문서 전 감사 `/tmp/gp-context-verifier.MSNyv7P3/audit-result.json` SHA
`d7405a28fb3e3cf0505549b61b8e5704f829484ced96cf922902a61a2484eb6a`/85참조가
원래 source/phase/JUnit/terminal·실패 전 단계와 현재성 조회를 결속한다.

## 실제 현재성 확인과 실행 전 차단

기존 승인 Spark helper의 현재 사용자25cp2·namespace/node/helper UID·boot1c87abbf/
restart3·hostPID/기존 privileged/RO host root·parent head026a3f42/Secret·제품5개 Ready1을
전후 확인했다. 기존 공급의 `rotation.previous`/Secret accepted 검사를 메모리에서만
사용했고 source365의 키/원문을 읽거나 내보내지 않았다. **27개 기록 명령exit0·preflight
원래session71117/PID4035843/driver exit0**이며 자격 원문은 출력·저장하지 않았다.

이후 공개 코드91074byte/SHA b24267a731bf3319470e96d034999f6b917627da9079efcaea55a3e8e38f6919를
같은 helper 자기 메모리로 보내27map/14비장착 load와 원래 FD 집합 복귀를 확인하려던
단계는 **자동 보안 검토가 프로세스 생성 전에 거절**했다. 검토는 이전14599byte 순수 메모리
검사 승인과 이번 kernel BPF 효과를 별도 범위로 판단했다. 원격 verify 프로세스/실제 BPF
결과 파일이 없으며 **실제 map/program 생성0·GPU/설치/DB 변경0**이다. 실행 거절을
verifier 실패 errno로 바꾸거나 우회하지 않았다. 정확한 코드·목적지·효과 범위로 사용자
승인을 요청했으며 수신 전 실제 수용을 주장하지 않는다.

## 최초 계획 이력 — 다음 개발·시험

구체 BPF 범위 승인 후 새HEAD의 소스/권한/UID/boot·parent/Secret/core5를 다시 대조하고
동일 고정 packet을 단회 실행한다. 이전 HEAD용 일회 guard를 재실행하지 않는다.
실제 거절/불명확 결과는 그대로 남기고 성공 시에도 비장착 qualification과 원래 source/
S1·물리 반환/fence·GPU 정산은 구분한다. 승인 대기 중 독립적인 공식 offline/중앙39
산출물 준비·검증은 계속할 수 있다.

P1-O3/R2의 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence, 실제 같은
사용자/source/S1/Raw/archive/headACK/유실·재전송·재시작/current·비영GPU 중앙 정산과
다중노드→동일P2→P3 무결성/공동복구/RPO-RTO/최종전수/RC는 계속 필수다.
SQL001..064/lock/원본11/동결45·보존35DB·역사Raw/Gap/Unknown·Credit·slot/source365를
보존했고 새 source/회계기/timeout·SQL·새project 우회0·**첫 배포판 미완료**다.
