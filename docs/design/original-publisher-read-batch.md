# 원래 publisher 전후 읽기와 실제 시간 대조

2026-11-08 · 중앙/gateway `3e2de0ec` / native `5ec9cace` 986파일 / schema068.
[현재 상태](status.md) · [검증](../evidence/original-publisher-read-batch-2026-11-08.json).
정상 사용자 GPU·비영 정산이나 첫 배포판 완료를 뜻하지 않는다.

## 실제 대조: NRI 중복 감소만으로는 빨라지지 않았다

`236a74c7`의 새 실행 deployment `d7e15d62-49fb-417c-8fec-e2bf68cdfe6e`,
group `80db9f99-19cc-4279-a527-a85ccb42439f`, attempt
`40e86b52-eb07-4f36-ac3f-97c9adc0f793`에서 양 노드의 실제 `OriginalObservationReadBatch` 사용을 확인했다.
준비15라운드/161.047초 뒤 첫 bind까지156.602초가 걸려 직전156초와 거의 같았다.
`start_before=17:37:24.304000Z`에 대해 첫 bind intent는 `17:38:14.813216339Z`였다.
이 시간은 NewAdmission의 시작 창을 만족하지 않는다. 원격 상세 예외가 없어 거절의 유일한 원인이라고 단정하지 않는다.
activation/start·정상 사용자 GPU·정상 비영 정산은0이다. 같은 attempt를 재시작하지 않았다.

원래 caller의 읽기 전용 current는 Spark1.743초/W1 2.972초였다.
같은 pinned kubeconfig의 `auth whoami`는0.301/0.076초, 고정 SSR raw POST는0.077/0.116초다.
따라서 원래 caller나 CLI discovery를 주원인으로 단정하거나 자격/transport를 새로 만들지 않았다.
publisher의 한 current-target 검사는0.670/0.615초, helper current는0.312/0.315초였고,
같은 helper의 공개 모듈 import 포함 exec는0.248/0.532초였다. 이는 정리 뒤의 개별 읽기 측정이지
실제 전체 Ready의 원인별 profile이나 개선 후 속도 수용은 아니다.

## 구현 계약

기존 한 source·한 라운드의 publisher `running` 검사는 link1회와 중앙 prefix 전후2회로 총3회였다.
두 노드·두 교차 라운드의12회를 **같은 원래 source별 전후2회, paired Ready 전체4회**로 묶었다.
NRI 전후4회·두 교차 노드 라운드·helper/로컬 outbox/중앙 prefix의 실제12 IO는 유지한다.

- 같은 원래 API/journal/link/reader만 사용한다. 객체 신원·등록/계획·NRI와 publisher head·PID/thread를 검사한다.
- 첫 읽기 전과 모든 읽기 후 publisher 전체4객체의 실제 UID/spec·현재 subject/권한·namespace/node/boot와
  image/restart/init 상태를 기존 `running`으로 재검사한다. 완료 전에는 Ready가 아니다.
- 매 IO의 실제 exec 권한과 subject, helper pin, 원문/서명·등록/source·head/ACK·응답 한도를 유지한다.
  실제 로컬/중앙 prefix 읽기를 생략하거나 source 자격을 다른 곳에 전달하지 않는다.
- 문맥은 최대2읽기이며 매 native 효과마다 새 문맥이다. 실패·완료·닫힘·foreign/thread/fork·head/정책 변경은 거절한다.
  publisher head/Ready 필드 변조 후 되돌려도 실패 문맥을 되살릴 수 없다.
- publisher Pending→Running은 그 문맥에서 승격하지 않는다. 다음 전체 호출만 새로 검사한다.
  NRI Pending/typed 종료와 다른 노드·최종 group/LWS/member/deadline 검사도 그대로다.
- 기존 개별 reader/link 경로는 각 IO의 publisher 전후 검사를 유지한다. 권한 캐시·기동 창 연장·자동 재시작·
  별도 회계기·반환/fence 권한을 추가하지 않는다. host 도구 변경으로 native/source/image 재공급은 필요하지 않다.

## 실제 중단 복구와 증거 경계

NRI2는437/425초·DurationElapsed/exit0, raw 최종 sequence49/115였다. observer restart0과 coordinator restart6을 구분한다.
coordinator의 복구 보고는 독립 소켓 stat(uid/gid0·0755)이나 물리 반환 증거와 같지 않다.
원래 frame2 exit0/FD 종료·자격 제거·namespace 복귀와 원문 S1 24,576바이트 불변을 확인했고,
이번 원래 UID의 관측22객체와 holder/egress4객체만 정리했다. system/trial Pod0·system quota0이다.

이번 사고 `1a830e7c-23c4-439b-991a-2ae238e42f97`만 기존 공식 접수·원래 파일 거절/봉인·기존 source의
자기4KiB/free/destroy·각4기록과 별도 개발 심사 계정의 현재 권한/CAS·원자 회계/감사로 처리했다.
결정 `8edbc8cf-31a3-4898-a1d8-d19e65dcd454`는 예약GPU2/hold780μC·연결quota6개만 반환한다.
과거 Unknown·원래 attempt 영구 retirement·물리 반환/정상 정산 false를 유지한다. 계정 분리는 독립된 사람의 심사가 아니다.
결정 전후35테이블 중7개만 변경/28개 보존·결정 재생/최종 조회 추가 쓰기0, 기존 source119/과거 S1/GET8/route/설치를 대조했다.

## 다음 필수 작업

관련11전체파일 고유499수집/499실행/499통과·신규12, 실패/오류/skip/중복0이다.
기존 관련10파일461/542.81초·경고4와 추가 원문 prefix 전체파일38/46.57초·경고2는 별도 실행이며 고유 사례만 합쳤다.
새 `/tmp` PG 종료·소스 pin 불변·Ruff/format4·명시적 package base mypy3을 확인했다. 전체 저장소 회귀는 아직이다.
초기 직접 pytest의 import 수집 오류, 소스 변경으로 무효화된 예비39통과, 존재하지 않는 파일명으로 pytest 전 중단,
mypy 실행 옵션/Optional narrowing 보정은 별도 보존했다. 예비/직전449는 최종499에 합산하지 않는다.
이 신규 실패/경쟁/문맥 사례는 TEST 관측·로컬 SQLite/PG이며 실제 allocation/fence 권한이 아니다.

이 publisher 보완의 **실제 시간 개선은 아직 수용하지 않았다**. 다음 새 원래 실행은 전체 Ready의 단계별 시간도
같은 caller에서 기록해, 또 실패할 경우 원인을 추측하지 않고 좁힌다. 같은 사용자 GPU 결과·독립 raw/headACK·
긍정적 종료/차단·기존 비영 usage/release/원장/Credit·claim CAS까지 연결한다.
지원 다중노드/ETA·실패/경쟁/재시작 P1 → 같은 설치 offline/TLS/분리DB/API·CLI·worker 사용자 여정 P2 →
비영 복원/RPO·RTO/고정RC·전체 회귀·runbook P3가 계속 필수다. 완료한 사고·공급/GET8·source 회전·driver/reset은 반복하지 않는다.
