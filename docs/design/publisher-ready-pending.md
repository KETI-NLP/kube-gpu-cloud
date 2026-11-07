# publisher 생성 전 일시적 관측 NotReady 처리

2026-11-08 · 중앙/gateway `3e2de0ec` · 노드 제품 `a9bb9961`/03531b09·986파일 · schema068.
[현재 상태](status.md) · [남은 필수 범위](../handoff/sol-development/04-remaining-work.md) ·
[검증 자료](../evidence/publisher-ready-pending-2026-11-08.json).
첫 배포판과 정상 사용자 GPU·비영 중앙 정산은 아직 미완료다.

## 실제 재현과 제한된 원인

새 deployment `44ed91c5-a92f-4193-85c0-b24dfc54dec8`, group `4d051c61-a75b-4ddb-b4f7-88fd9042b440`,
attempt `85380388-850c-45cc-9355-f9a3d08a04a6`를 현재 설치에서 실행했다.
독립 template에 controller recipe를 준비·해시·publish 전에 고정했고 기존420초 기동/60초 사용,
120초 drain·자격1800초/native 최소1500초·관측 최대600초를 그대로 사용했다.
이전 실패 packet·과거 시각·정책 revision은 바꾸지 않았다.

양쪽 원래 bootstrap 뒤 중앙 admission과 NRI/publisher 준비를 진행했다. 진행12라운드 뒤
outer NRI Ready와 publisher 초기화 내부의 새 NRI 검사 사이에서 live nonterminal NotReady가 반환됐다.
기존 reader는 이를 일반 오류로 올려 원래 호출을 중단했다. 이후 같은 관측 객체는 다시 Ready였다.
관측 재시작·더 높은 권한·driver/source 교체가 필요하다는 증거는 아니다.
수동 진단 후 남은 기동 여유로 전체 native 장벽을 안전하게 진행할 수 없어 공식 중지했다.
bind/activate/start·정상 사용자 GPU·비영 정산은0이다. deadline을 연장하거나 과거 packet을 재전송하지 않았다.

원래 native frame2는 exit0·자격/FD 정리·namespace 복원·no-runtime-attempt를 보고했다.
양 관측 프로세스도 exit0, 관측 보고 수명은556/543초다. 종료는 물리 반환/회계 권한이 아니다.
같은 journal의 알려진 UID와 자기 holder/egress 총23개만 정리하고 원래 호출 프로세스·자기 tunnel을 종료했다.
원래 S1은 각12,288바이트/합계24,576바이트로 SHA/head가 같고 source119파일도 보존했다.

## 이번 실행만 공식 복구

사고 `bfb57321-df31-405e-b30c-6edd291bae4a`에 원래 종료·S1 custody를 접수하고 원래 attempt를 영구 retired했다.
같은 원래 실행의 새 admission 차단·원래 S1 inode 불변 봉인과 쓰기 열기 EPERM을 확인했다.
기존 source로 각 노드 자기4KiB 생성·해제·context 종료의4기록을 검증했다. status/replay는 GPU를 재호출하지 않았다.
별도 기존 플랫폼 계정의 공식 원자 결정 `2924f1ab-82da-4ad8-95fd-0470c5c44664`로
해당 GPU예약2/hold1,020μC·quota6개만 반환했다. 계정 분리는 독립된 사람의 심사가 아니다.
선택35테이블은7변경/28동일이고, 금액0의 기존 `IncidentDisposition` 원장 표지·event·audit·idempotency가 각1개다.
같은 키 재전송과 최종 조회의 추가 쓰기는0이다. 이전 사고·현재 route UID/spec·GET8·설치/boot·system0을 보존했다.
과거 사용량은 Unknown, 운영 손실/상한은 null이다. 물리 반환·과거 측정·정상 정산·실행 허가 false를 유지한다.
timeout/임의 SQL 해제나 새 회계기는 없다. 이 사고 종결은 정상 사용자 GPU/비영 정산 수용이 아니다.

## 구현 계약

`RuntimeReadyFilesReader`는 기존 lifecycle이 현재 권한·대상·UID/source/boot/head를 검증한 결과 중
정확한 boolean `observer_ready=False`, `terminal_observed=False`만 `RuntimeReadyPending`으로 구분한다.
읽기 전 Pending이면 host helper를 호출하지 않는다. 읽기 후 Ready→Pending이면 읽은 Ready/plan을 반환하지 않는다.
읽기 후 helper 신원/상태·journal head·관측 신원 drift를 먼저 거절하고 Pending으로 분류한다.
종료·잘못된 boolean·권한·helper·파일·해시·통신 오류는 성공이나 Pending으로 바꾸지 않는다.

paired preparation은 publisher 초기화가 **생성 intent/POST 전에** 낸 이 타입만 잡는다.
publisher journal 전체가 호출 전과 같을 때만 `ObserverPending`을 반환하고 현재 사용자 graph와 deadline도 재검사한다.
다음 명시적 진행 호출은 같은 owner/journal과 새 현재 검사를 사용해 다음 객체 하나만 만든다.
기존 부분 생성 prefix는 유지한다. 응답 유실·불명확한 생성 결과는 기존 GET-only reconcile 대상이며
이 변경으로 재POST·adoption·자동 재시작·권한 캐시·예산 갱신을 허용하지 않는다.

이번 변경은 개발 호스트 도구2개뿐이다. 기존03531b09 노드 설치물·native closure·관측 이미지는 바뀌지 않아
재설치·source 회전·driver/reset·RBAC/서비스 변경은 하지 않는다. 새 정상 실행에서 이 경로의 실제 수용은 별도로 필요하다.

## 검증 기록과 다음 작업

관련12전체파일은 **551수집/551실행/551통과**·신규24·실패/오류/skip/중복0·경고4·581.82초다.
새 `/tmp` PG 종료·소스 불변·Ruff/format3·mypy2와 SQL001..068/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
별도 신규24개 집중 시험도24수집/24실행/24통과·경고2·68.56초이며 최종551에 합산하지 않는다.
실제 로컬 journal/API/새 `/tmp` PG를 사용했으며 Kubernetes·native/GPU·계산 권한은 TEST fixture다.
이 읽기 전/후 경쟁, 부분 prefix0..3, 재개 시 한 번 생성, helper UID/재시작/spec drift,
잘못된 응답·terminal·일반 오류·journal 변경·사용자 graph drift·다른 thread 거절을 포함한다.
첫 실행의 fixture 연결 누락24 setup 오류와 중단/teardown 오류는 원본을 보존했다.
그 실행의 JUnit 보고83건 중59통과는 최종 결과에 합산하지 않는다. 해당 `/tmp`와 시험 PG는 종료/제거를 확인했다.
최종551과 집중24·중단 실행·직전947은 합산하지 않으며 전체 저장소 수집/회귀는 아직이다.
원래 실행495참조·공식 복구177참조·로컬12참조의 별도 audit와 검증 자료에 결과를 고정했다.

다음은 같은 설치에서 새 정상 사용자 실행의 모든 bind/activate/start·실제 GPU·독립 원문/headACK·
긍정적 종료/재실행 차단·기존 비영 usage/release/원장/Credit/claim CAS를 같은 실행 ID로 수용하는 P1-O2/O3다.
이후 지원 다중노드 학습/LWS/ETA·실패/경쟁/재시작 P1 → 같은 설치 공식 사용자 여정/필수 glue 통합 P2 →
비영 복원/RPO·RTO/고정RC·전체 회귀/runbook P3다. 정상 실행 대신 사고 종결을 완료로 계산하지 않는다.
