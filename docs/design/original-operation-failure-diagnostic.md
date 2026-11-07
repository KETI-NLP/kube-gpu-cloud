# 원래 실행자 거절 진단과 첫 효과 장벽

2026-11-08 · P1-O2/O3 진행 중. 정상 사용자 GPU·비영 정산의 수용 문서가 아니다.

## 실제 확인과 미확정 원인

기존 설치에서 새 group `7289250a-9d99-4110-ad9a-5cbb1168c543` /
attempt `d1ddcc4e-f0c3-4414-83cc-4fbd5b57cc43`의 원래 실행자와 관측을 한 번 준비했다.
publisher 읽기 묶음의 실제 Ready 두 번은 43.168초·41.626초였고 둘 다 true였다.
각 호출은 auth32/get100/고정 review20/helper exec4/observer exec4/publisher exec4를 수행했다.
현재 권한·두 교차 노드 라운드·실제 helper/local/central 원문과 head/ACK 읽기는 생략하지 않았다.
이 측정은 같은 원래 호출의 시간·고정 분류만 기록하며 인수·자격·관측 원문을 profile에 넣지 않았다.

첫 bind intent는 `18:33:48.009320Z`, start_before는 `18:33:54.030000Z`였다.
기동 제한보다 약 6.021초 전에 요청했지만 0.697초 뒤 기존 포트에서 거절됐다.
마지막 관측 준비 후 bind까지 95.314초로 직전 156.602초보다 짧아졌다.
양 노드 UTC와 개발 호스트의 왕복 측정 오차 구간은 약 ±0.28초 이내였다. 시계를 변경하지 않았다.
같은 실제 member/template의 읽기 전용 compile도 통과했다. 이것은 현재 admission/Driver 생성/실행 허가가 아니다.
따라서 시간 초과·시계 차이·템플릿 자체 컴파일을 유일한 원인으로 확정하지 않는다.
원격의 기존 실패 응답에는 원인 위치가 없었다. activation/start·정상 사용자 GPU·비영 정산은 0이다.

## 구현 계약

새 원래 packet의 실패 응답에만 선택적 `gpu-platform-original-operation-failure/v1` 진단을 추가한다.
예외 형식은 고정 enum이며 위치는 공개 코드의 고정 component/행 번호, 최대 12개·4KiB다.
숨겨진 context/cause도 최대 4개·각 64 frame만 조사한다. 메시지·args·locals·소스 줄·임의 파일명·
절대 경로·요청/자격을 읽거나 내보내지 않는다. 순환/고장 난 예외는 최소 OtherError로 축소한다.
`authority=false`는 필수이며 추가 필드·권한 주장·과대/잘못된 위치는 거절한다.

같은 원래 pipe의 검증된 실패 응답만 typed 거절로 전달하고, 순서는 기존 pending 소비 규칙을 따른다.
예전 진단 없는 응답은 그대로 거절하며 원인을 만들지 않는다. 잘못된 진단/성공에 붙은 진단은
transport-rejected와 같은 pending을 보존한다. timeout은 같은 원래 요청의 늦은 응답만 관측한다.
어느 경우에도 FIRST/effect 표식을 되돌리거나 재전송·재시작·자동 반환하지 않는다.
sequence는 검증된 진단만 불변 stopped 기록에 보존하고 uncertain 상태를 유지한다.

첫 bind 직전에 같은 전체 Ready를 연속 두 번 실행하던 중복 한 번을 제거한다.
성공 경로는 bind2/activate2/start2 각각 **새 전체 Ready 한 번, 총 6번**이다.
그 사이의 현재 권한·원래 owner/PID/thread·graph·deadline·source/raw/headACK 검사는 유지한다.
첫 Pending은 효과0/awaiting-observer, 첫 효과 이후 Ready 철회는 uncertain·다음 효과 차단이다.
권한/Ready 캐시·기동 창 연장·새 회계기·설치/driver 변경은 없다. 이미 닫힌 원래 실행에는 적용하지 않는다.

## 다음 수용 순서

관련10전체파일은382수집/382실행/382통과·신규21, 실패/오류/skip/중복0·경고2·159.47초다.
초기363의327통과/1횟수 단언 실패/35 환경 오류와 태그 보완 전363통과는 최종 수에 합산하지 않는다.
기존 system-Python/offline Go cache와 새 `/tmp` PG를 썼으며 검사 완화 없이 고정 소스/PG 종료,
Ruff/format6·mypy3·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다. 전체 회귀는 아직이다.

원래 frame2 exit0/FD·자격 제거·namespace 복귀·S1 24,576바이트 불변과 NRI437/424초 exit0/DurationElapsed·
raw49/114, 독립 socket stat·이번26 UID 정리/system quota0을 확인했다. observer restart0/coordinator restart6이다.
이번 사고c4555bf2만 기존 공식 custody/원래 S1 거절·봉인·기존 source의 자기4KiB/free/destroy 각4기록과
별도 개발 계정 결정36e92722로 종결했다. GPU예약2/hold780μC·quota6만 반환하고 Unknown 이력·영구 retirement·
물리 반환/정상 정산 false를 유지한다. 계정 분리는 독립된 사람의 심사가 아니다.
결정35테이블 delta7/보존28·재생 추가 쓰기0·기존 source119/과거 S1/GET8/route/설치를 대조했다.
기존 접수 어댑터의 사유에 남은 기동 창 지연 표현은 원인 확정 증거가 아니다. 실제 시간 대조가 우선하며
이미 접수된 불변 기록을 바꾸거나 접수를 재전송하지 않았다.
[검증 기록](../evidence/original-operation-failure-diagnostic-2026-11-08.json)은 비공개 감사475/174참조로 연결한다.

검증된 새 packet으로 bind 거절 위치를 확인하고 해당 원인을 좁힌다. 완료한 source 회전·공급·GET8·
driver/reset이나 종결 사고를 반복하지 않는다. 같은 정상 사용자 GPU 계산·독립 raw/headACK·긍정적 종료/차단과
기존 usage/release/원장/Credit/claim CAS의 비영 정상 정산이 P1의 필수 잔여다.
지원 다중노드/ETA·실패/경쟁/재시작 P1 → 같은 설치의 offline/TLS/분리 DB/API·CLI·worker P2 →
비영 복원·RPO/RTO·고정 RC·전체 회귀·runbook P3를 끝낸다. 선택 기능은 추가하지 않는다.
