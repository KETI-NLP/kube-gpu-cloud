# 장착 전 검사 보정본의 실제 설치·관측 자격·중앙 정렬 수용

2026-11-02 · 기반 `2f9323d6` · v0.829 후속 / schema066.
[검증](../evidence/native-preflight-deployment-2026-11-02.json).

## 이번에 완료한 범위

직전 [보정](native-pre-effect-census.md)의 제품2모듈을 포함한933/0e14를 실제 적용했다.
새 기능·다른 클러스터·별도 회계기를 추가하지 않았다. 기존 개발 전용 W1/Spark와 이미 승인한
설치/TLS 반입/source CAS/기존 중앙 갱신 범위에서 재승인 질문 없이 수행했다.

두 노드의 새 prefix에 기존 공식 V6를 각1회 설치했다. 각45자료·933파일·CLI27을 확인하고
별도 읽기 전용 helper로 이전 설치 manifest38/53개와 기존 source246/247파일을 대조했다.
FIRST layout29/빈 native root/seed2/CNI6/공개 도구8씩을 준비했다. 준비 Pod는 hostPID 없이
SYS_CHROOT만 사용하고 RW mount는 정확한 새 prefix로 제한했다. CNI 자격 복사/실행은 없다.

원래 source4 ID의 현재 권한·revision을 확인해 기존 v2 CAS4→5로 build/epoch/key를 연결했다.
정확 replay·FIRST16CLI exit0·독립 현재 등록4개/옛 자격401 네 개를 확인했다.
기존493/새82파일과 원래 키·epoch·Gap을 보존했다. source 등록·감사 DB쓰기는 실제 발생했다.
중앙 session/retained/ACK는0이며 source 등록을 관측 원문이나 물리 권위로 해석하지 않는다.

중앙 offline7wheel/31의존·CLI27/복구help3/모듈54·pip check·933파일을 검사했다.
기존129 image tag를 보존하고 새 ref만 TLS18766으로 W1에 반입했다. ref/content 검증과
hostPath 없는 CPU smoke exit0/restart0 뒤 임시5객체를 원래 UID 조건으로 정리했다.
원래 설치 이력의 Secret1/Deployment4 UID와 현재 RV를 확인해 서버 dry-run5·실제 CAS5를
수행했다. Ready3/user-worker0·분리 DB 역할·Secret 비-release 자료를 유지했고 replay 교체0이다.
이후 별도 controller readback4·공식 CLI GET4·source5/옛401×4를 다시 확인했다.

최종 노드/중앙 payload는933/0e14로 일치한다. 설치4/FIRST4/source4/import·smoke5의
총17객체를 원래 UID/RV로 정리하고 system quota 사용0을 확인했다. 기존 DB Pod UID Ready·
PVC2 Bound·이름 지정 GET4 규칙/UID를 보존했다. 현재 API의 `gp_api`·verify-full TLS·
READ ONLY도 별도 조회로 확인했다. 드라이버/reset/재부팅/서비스 중지·GPU/BPF 호출은 없다.

## 실제 시험과 로컬 회귀 구분

| 실행한 관련 전체 파일 묶음 | 파일 수 | 수집 | 실행·통과 |
| --- | ---: | ---: | ---: |
| 설치·내용 대조 | 3 | 84 | 84 |
| FIRST 준비 | 5 | 122 | 122 |
| source 설치·CAS·재실행 | 5 | 333 | 333 |
| 중앙 갱신·중지 유지·DB 역할 분리 | 5 | 356 | 356 |
| 합계 | 18 | 895 | 895 |

같은 JUnit ID895개·18파일의 중복/실패/오류/skip0·full source4793와 중앙6 SHA 고정이다.
별도 중앙 collect356은 실행0이며 실제356의 ID와 같으므로 가산하지 않는다. fresh `/tmp`
PostgreSQL만 일반 호스트 사용자권한에서 사용·잔여 postmaster.pid0·보존35DB 접근0이다.
신규 TEST0·제품/script/TEST 추가 변경0·이번 Ruff/mypy 재실행0·프로젝트 전체 수집/전수0이다.
직전 구현922/신규18은 별도 증거이며 이번 통과에 이월하지 않는다.

private 감사 조립의 최초 읽기 검사는 installer의 `created-policy.json`을 다른 묶음의
`created-networkpolicy.json`으로 가정해 실패했다. 실제 생성 영수증 이름에 맞춰 대조만
수정했다. 제품/수용 조건 완화·설치/source/rollout 재시도는 없다. 완성 전 중앙 영수증을
미리 읽은 검사는 부재로 끝났으며 실제 성공으로 세지 않았다. 최종 audit477참조 SHA는
`8d934341f43bb8420304dd9da54b186d0520829ce39022e39acc52f7417bcdf0`다.

## Unknown과 다음 필수 작업

현재 ExecutionUnknown/revision6·Credit 보류180/청구0·각 quota GPU예약2·원문92파일을
유지했다. 앞선 [실제 기한 초과](operating-r2-deadline-recovery.md)와
[원래 회수 근거 부재](operating-r2-bounded-progress.md)가 확인돼 있다.
전원 재기동 탓이라고 단정하거나 이번 배포/빈 root/API 부재/옛 자격401을 반환 증거로 쓰지 않는다.
개발 전용임은 계속 시험할 승인 범위이며 Unknown을 임의 SQL·timeout으로 지울 근거는 아니다.

다음 P1-O3/R2는 현재0e14/source5에서 실제 새 원래 owner/lease의 장착 전 census와
native/독립 반환 제어 인계·실패/경쟁/재시작·Unknown 정상 복구 조건을 검증하는 것이다.
이번 설치/준비/중앙 정렬을 반복하지 않는다. 만료 사용자 선언을 고쳐 권한처럼 사용하지 않는다.
이어 같은 개발 GPU의 적격 사용자 LWS/NRI/raw/archive/headACK/current·독립 allocation/반환·
기존 중앙 비영 원자 정산/다중노드→동일P2 API/CLI/worker 여정→P3 운영/복구/RC를 수용한다.
이번 새 원래 owner 함수 실행·GPU/NRI/물리 반환·비영 정산 수용0·첫 배포판 미완료다.
