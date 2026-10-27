# 원래 pidfd 종료 확인 뒤 mode41 원문 보존

2026-10-25 · v0.829 후속 / schema064 · 기준 `325b41ba`.
[검증 기록](../evidence/exited-client-storage-retention-2026-10-25.json) · [직전 전체 alias 연결](client-storage-backing-links.md).

## 2026-10-27 후속 — 동시 호출 TEST의 head custody

[최신 검증](../evidence/terminal-cas-concurrency-2026-10-27.json).

첫 종료의 CAS-before-pidfd/Read와 현재 권한 재검사는 바꾸지 않았다. 전수의 actor 경쟁
TEST가 worker마다 보호 API 밖에서 `journal.state()`를 조회한 뒤 head를 넘겼다. 공유 SQLite
저널의 custody 밖 snapshot을 경쟁시키는 것과, 같은 사전 head로 보호 API를 경쟁시키는
것은 다르다. 원래 실패는 GSPRawStale이며 정확한 내부 interleaving은 별도 계측하지 않았다.

TEST의 허용 actor/비허용 thread 두 분기 모두 부모에서 head 하나를 고정한다. 기존 raw/actor의
동시 첫 Read 계약과 같다. 새 TEST2사례는 barrier로 시작을 맞추되 stale 거절 뒤 정상 호출을
진행한다. 이 순서는 시험 제어일 뿐 timeout 반환/권한이 아니다. stale 또는 비허용 thread는
pidfd/Read/저널/종료 시도·원래 capture를 바꾸지 못하고, 정상 원래 owner는 Read/Raw 각1회와
같은 뷰를 유지한다. COMMIT 뒤 stale head 재호출도 원문·뷰·관측 횟수가 불변이며 물리/회계
권한은 false다. fixture·나머지12함수 AST는 같고 제품 모듈 변경0이다.

집중6통과와 관련5전체파일162수집/실행/통과·486phase·3 exit0를 별도로 기록한다.
집중6과 처음 보정 소스의5통과/1실패는162에 합산하지 않는다. 그 초기 실패는 비허용
thread가 API 전에 helper의 무보호 저널 조회에서 ValueError를 낸 사례이며 두 분기 보정 후
재검증했다. source4369 고정·정적5·원래 프로세스 모두 종료·정확한 새/tmp PG 잔여0이다.
전체31,468은 두 번 동일한 수집 수이지 전수 통과가 아니다. 실제64 재실행·GPU/DB/source/
Unknown/Credit 변경·보존35DB 접근은0이며 아래 구현 당시 이력과 실제 P1 잔여를 보존한다.

후속 [인증된 history 종료 제어](exited-history-controller.md)는 기존 private controller에서
이 원래 수집 경로·Planned End/Cleanup·bound outbox copy를 명시적으로 요청한다.
아래 구현 당시 시험과 실제 수용 수준은 그대로 보존한다.

## 보완한 종료 경로

기존 사용자 관측의 최초 해석은 원래 init의 live 검사를 요구했다. 사용자 프로그램이
종료한 뒤 정리 관측을 수집하면 Raw는 남아도 사용자 뷰를 만들 수 없었다. 이미 검증한
동일 Raw/뷰의 재전송과, 종료 뒤 처음 수집·해석하는 작업은 별개다.

선택된 기존 mode41에만 명시적 `retain_exited`를 추가했다. 원래
`OriginalTargetDriverLifecycle.retain_exited_rm_history`가 같은 history·S1을 사용하고,
기존 relay가 있으면 동일 outbox로 복사한다. 새 source·mode·hook·wire·journal·회계기는 없다.
worker의 자동 종료 판단이나 실제 physical backend를 구현했다고 하지 않는다.

일반 `retain`, Create/Start의 live 검사와 과거 holder-loss→Gap 동작은 유지한다.
live 검사 실패를 종료로 바꾸는 fallback은 없다. 양성 Exited가 있어도 Start·GPU 반환·
fence·독립 End·완전 allocation inventory·Credit 정산 권위를 부여하지 않는다.

## 원래 custody와 순서

1. 원래 owner PID/thread와 현재 source·scope·epoch·capture·모듈·권한을 검사한다.
   fork/비허용 thread는 상속 잠금보다 먼저 거절한다.
2. 첫 종료 시도에는 원래 Begin/Ready와 Create에서 COMMIT한 사용자 cut이 필요하다.
   Read/Raw/End가 이미 있으면 새 종료 시도로 채택하지 않는다. CAS는 사용자 pidfd
   관측·Read 소비보다 먼저 검사한다.
3. 같은 `OriginalNativeCurrentReader`, 원래 `SandboxProcessCustody`, 생성 때 보유한
   pidfd·cgroup handle과 원래 process/cut을 확인한다. `_held` 복원이나 PID 재탐색은 하지 않는다.
4. `SandboxProcessCustody.observe_state`는 원래 pidfd의 양성 상태를 cgroup 검사 전후에
   확인한다. 원래 FD·inode/path·owner·snapshot이 바뀌거나 읽기 오류/상태 전이가 있으면
   거절한다. 없음·404·permission 오류·HUP만으로 Exited를 만들지 않는다.
5. 양성 Exited 뒤 기존 one-shot Read intent→Raw COMMIT→동일 decoder를 실행한다.
   사용자 뷰 해석 전후에도 원래 holder/Exited/current를 검사하며 같은 Root·전체 backing
   alias·저장소 그래프를 유지한다. 초기 범위는 원래 cgroup이 유지된 Delete 이전이다.
   삭제된 cgroup이나 사라진 owner를 복원하는 경로가 아니다.
6. Raw COMMIT 응답 유실은 같은 원래 종료 시도만 재진입해 동일 원문을 해석한다.
   새 capture/holder가 기존 Read/Raw를 채택하지 못한다. 불확실한 Read는 재표본하지 않는다.

종료 직후 수집도 비동기 정리 완료를 뜻하지 않는다. 미해결 backing/firmware 효과는
그대로 남는다. 이미 live로 해석한 Raw를 새 종료 증거로 재라벨하지 않는다. 성공한
동일 Raw/뷰의 후속 복사는 metadata replay이므로 새 pidfd 관측이나 물리 증명이 아니다.

현재 권한을 잃으면 기존 mode의 ScopeLost를 먼저 sticky로 남기고 원래 관측 FD를
정리한 다음 기존 End/Cleanup admission을 시도한다. admission이 막혀도 로컬 FD 정리를
미루지 않는다. 권한을 복구해도 관측 연속성을 되살리지 않는다. Read 뒤 실패는 Raw와
원래 Gap/ScopeLost를 보존한다. 역사 Unknown·Credit·slot을 해제하거나 새 source로 우회하지 않는다.

## 실제 실행한 시험과 실패 기록

제품3·TEST3파일을 변경했다. 8개 전체 파일을 같은 4310파일 SHA로 세 프로세스에 나눠
**205수집/205실행, 203통과·2실패**, 615phase로 마쳤다. 각 원래 exit는1/0/0이다.
실패2개는 새 fork TEST helper가 보호 API를 호출하기 전에 자식에서 journal head를
읽어 상속한 부모 metadata 잠금을 기다린 문제였다. 나머지150건 묶음은 각각57/93통과다.

제품 SHA는 그대로 두고 TEST fork 함수 하나만 보정했다. 부모에서 head를 고정하고
history와 바깥 lifecycle의 PID 거절을 따로 확인한다. 저장소 소스의 최종 집중 검증은
**17수집/17실행/17통과**, 51phase·원래 exit0·source 전후 동일이다. 고친 fork2개와
실제 disposable CPU child/pidfd15개를 포함한다. **서로 다른 TEST 소스를 합쳐 최신
저장소 전체205통과라고 보고하지 않는다.** 전체 프로젝트 수집·전수 실행도 이번에는0이다.

전체 실행에는 직접/actor 종료 관측, stale CAS·live/누락/permission·holder/FD/cgroup/cut
교체, Raw COMMIT 전후 응답 유실·새 wrapper 미채택·일반 live 경로 fallback 거절,
Read 뒤 손실·권한 회수·동시 종료 요청, 기존 Create/Start·Raw 계약 회귀가 포함된다.
같은 원래 사용자 S1의 API/archive/headACK·중간 Raw 응답 유실·키 없는 outbox 재시작에서
서명 원문·그래프 객체와 로컬 비영 ledger/Credit hold/reservation/quota가 보존됐다.
이 통합 시험의 GPU·OCI·cgroup 양성 입력은 TEST이며 실제 pilot 수용이 아니다.

초기19건의17통과/2실패는 TEST cut이 저장소 호출을 제외한 준비 문제였다. 다음 단일
진단1실패는 synthetic Held의 OSError를 실제 pidfd 예외와 혼동한 TEST 기대값이었다.
그 사이201수집 실행은22 call(20통과/2실패) 뒤 원래 시험 PID를 확인해 중단했고,
pytest tmp_path 정리 KeyError와 exit1도 보존했다. 집중6통과와 임시 TEST overlay fork2통과는
보조 진단이며 최종17에 합산하지 않는다. 제품 필터·live 검사·권한을 완화하지 않았다.

최종 Ruff check/format6파일·제품3파일 mypy·diff 검사가 통과했다. 새 전용 `/tmp`
PostgreSQL session2개는 정상 종료했고 해당 경로 잔여 postmaster.pid는0이다.
보존35DB·실제 DB·cluster/GPU/BPF/source·설치/전환 작업은0이다. SQL001..064·uv.lock·
원본11·동결45를 보존했다. 원래 collection/phase/JUnit/PID/birth/terminal·source SHA와
진단 실패는 `/tmp/gp-exit-window.ioF8LDBz/audit-result.json`의83참조에 결속했다.
감사 SHA는 `fa548d0e40d46d4c6439893115bd26a6b52642c905505fd871a9a95588f38daf`다.
`/tmp` 기록을 영구 backup이나 RPO 수용으로 표시하지 않는다.

## 배포 상태·미완료 조건·다음 개발과 시험

중앙4개·Spark의 기존907 설치물은 그대로다. 이번 제품3모듈 및 직전 readiness/alias
제품 수정은 아직 배포하지 않았다. 이전 실제 Ready·DB149·actual64 결과를 이번 소스의
새 실제 수용으로 표시하거나, 완료한 supply/install/import/CAS·ALL/reset을 반복하지 않는다.

다음 필수 티켓은 **P1-O3/R2**다. 같은 실제 user/source/epoch/holder의 실행 전 S1과
이번 명시 종료 경로를 Raw/archive/headACK·응답 유실/재전송·재시작/current로 잇고,
적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence composite를
검증해야 한다. 이 진단 뷰·free-return·Exited·ACK를 physical backend로 승격하지 않는다.

기존 중앙의 실제 비영 GPU/LWS 정산·지원 다중노드 → 동일 설치의 P2 공식
offline/TLS/분리 DB/API·CLI·worker 사용자·복구 여정 → 고정 P3/RC·최종 전수 회귀가
필수 잔여다. 선택 센서를 늘려 종료 시점을 미루지 않는다. **첫 배포판은 미완료**다.
