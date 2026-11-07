# 같은 실행의 관측 수집 예산

2026-11-08 · 기준 `3ce90bb4` · 중앙/gateway `3e2de0ec` · DB schema068.

후속: [변경 관측 이미지 실제 공급](observer-capture-image-acceptance.md)을 두 노드에서 완료했다.
아래 구현/426 시험은 직전 증분 기록이며 새 실제 GPU/비영 정산 수용과 구분한다.

## 실제 원인과 범위

새 deployment `d96330ec` / group `ba699ceb` / attempt `211b1209`에서 검증한 native backend
`10.1.92.12:6443`와 정확 egress를 사용했다. 두 노드 NRI stage와 observer가 실제 Ready에 도달했다.
이전 API TCP timeout은 재현되지 않았다. 그러나 observer의 고정 100초 수집이 publisher 준비와
현재 prefix 재검사 도중 끝났다. 두 Pod는 `DurationElapsed`/`Gap(LocalClose)`·exit0/Completed다.
Spark는 15:19:10→15:20:50 UTC, workstation1은 15:19:17→15:20:59 UTC다.
이는 GPU나 권한/driver 문제가 아니라 **준비·검사 시간보다 짧은 관측 수명** 문제다.

공식 reserve/prepare/route/start 뒤 두 publisher 객체까지 준비했지만 원래 native bind/activation/start는
모두 0이다. 사용자 GPU 결과·비영 사용량·정상 정산으로 수용하지 않는다. 일반 사용량과 반환을 서명할
서로 다른 비관리자 principal 두 개를 기존 API로 만들고 같은 그룹의 meter source 두 개를 등록했다.
자격/OIDC 연결·관리 권한·membership은 추가하지 않았고 기존 native source4의 키/epoch도 바꾸지 않았다.
이 계정 분리는 별도 사람의 독립 검토를 의미하지 않는다.

## 구현 계약

`ScheduledObserverFactory`는 원래 그룹의 전체 `deadline`과 현재 UTC 차이를 올림한 뒤 원문/ACK drain
120초를 더한다. 같은 예산을 NRI plan과 publisher plan에 고정한다. 최대 600초를 넘거나 deadline이
이미 지났거나 시간대가 없으면 FIRST 표식·source 키·원격 객체 생성 전에 거절한다.
그룹 deadline에는 기존 시작 창과 배정 시간 상한이 들어 있다. 이를 연장하거나 사용자의 실행 시간을 늘리지 않는다.

- node-scoped plan의 명시적 `capture_budget_seconds`는 정수 1..600만 허용한다.
  Pod deadline은 수집 예산+50초, publisher는 같은 예산+20초다.
- canary의 단회 수집과 publisher 전송도 최대 600초다. 자동 재접속·재시작·키/epoch 회전은 없다.
- renderer와 lifecycle CLI의 `--capture-budget-seconds`를 journal 옵션·재검증·terminal 비교까지 전달한다.
  예산이나 plan이 바뀌면 기존 이력을 다시 열어 바꾸지 못한다.
- 옵션 없는 과거 shared 30초/node-scoped 100초·Pod 150초 계획과 receipt는 그대로 검증한다.
  legacy shared identity에는 새 예산 override를 허용하지 않는다.
- 원문/ACK 중첩 조회 도중 원래 observer가 끝나도 boolean barrier는 해당 typed 진단만 false로 처리한다.
  다른 노드·현재 graph와 source/head는 계속 재검사하며 권한·전송 실패·신원 변경은 숨기지 않는다.

수집 시간 만료는 여전히 Gap이며 GPU 반환·현재 fence·정산 권한이 아니다. publisher window 종료도
observer를 닫거나 Gap을 대신 쓰거나 원문을 변조하지 않는다. 정상 정산은 기존 중앙 usage/release·
원장·Credit·현재 권한·CAS·원자 감사 경로만 사용한다.

## 실제 정리와 배포 경계

원래 caller/pipe를 유지한 채 공식 Stop, 두 원래 frame의 exit0/자격 제거·기동 없음과 S1 24,576바이트
불변을 확인했다. 실제 observer/coordinator의 정상 종료·restore 보고를 원래 lifecycle에 보존하고,
독립 host stat으로 양 노드 socket의 원래 0:0/0755를 검증했다. 이번 직접 객체 26개만 원래 UID 조건으로
정리했고 stage 자식도 부재이며 system Pod/quota 사용은 0이다. source119·과거 S1/봉인은 보존했다.
개인 cleanup composer의 namespace/이름 shadow와 중복 기록 거절은 원문을 보존하고 요청 전 지점부터만
이어 받았다. 정리·Stop·GPU 작업을 자동 재시도하지 않았다.

새 사고 `cfe56c54-b6c0-4642-9b02-06a2155aaf89`는 원래 custody·정확 S1 inode 불변 봉인·기존 source의
각4기록/자기 CUDA 4KiB 검증·free/destroy와 기존 별도 관리자 계정의 현재 권한/CAS/원자 결정으로 종결했다.
resolution `8379656e-3a0a-4ca2-9e3c-0f9d961f660e`는 GPU예약2/hold780μC를 반환하지만
미측정 이력 Unknown·원래 attempt 영구 retired를 유지하며 물리 반환/정상 측정 정산은 false다.
status/명시적 재생은 GPU를 다시 호출하지 않는다. 이전 사고를 다시 열지 않았으며 별도 사람의 독립 심사도 아니다.

당시 canary300 상한 이미지에는 새 예산을 보낼 수 없었다. 후속에서 변경된 canary 이미지를 offline 공급·검증했다.
**정정:** publisher는 renderer가 현재 script를 새 Pod command에 literal로 넣으므로 옛 이미지의150초 script를
로드하지 않는다. publisher 이미지 교체가 필수라는 당시 설명은 잘못됐다. 실제 필요한 canary 공급은 완료했다.
권한·host mount·socket 정책·driver/reset은 추가하지 않았다.
새 원래 packet의 자격 유효 기간도 준비부터 그룹 종료·drain까지 대조하고 현재 인증 재검사를 유지한다.

## 검증과 다음 티켓

관련10전체파일 **426수집/426실행/426통과·신규38**, 실패/오류/skip/중복0·경고4·475.47초다.
초기414에서 계획 옵션 전달 누락4실패·PG fixture 기동60오류/350통과를 보존했다. 옵션 전달을 보완하고
새 `/tmp` PG로 같은10전체파일과 중첩 종료 경쟁12개를 다시 실행한 결과가426이다. 초기·직전304는 합산하지 않는다.
새 PG pidfile0·Ruff/format12·명시적 package base의 mypy7모듈을 확인했다. 전체 저장소 수집/전수는 아직이다.

실제 사고 종결·시험 수치와 감사 해시는 [검증 자료](../evidence/observation-capture-budget-2026-11-08.json)에 기록한다.
합성 NRI/host 양성을 실제 allocation/fence 또는 사용자 GPU 수용으로 승격하지 않는다.

이번 사고 종결과 후속 관측 이미지 공급은 완료했다. 다음은 새 packet 자격 수명 대조 후
같은 새 사용자 실행의 GPU 결과/독립 raw·headACK/
긍정적 종료·차단/비영 중앙 정산과 원래 claim CAS다. 완료한 이전 사고·source 회전·GET8·driver 작업을
반복하지 않는다. 지원 P1 실패/경쟁/재시작, 동일 설치 P2 설치/사용자 여정, P3 비영 복원·RC/전체 회귀는 남는다.
