# Pod/runtime 정책 수정본의 실제 공급과 해당 실행 복구

2026-11-08 · 제품 `a9bb9961` / 중앙·gateway `3e2de0ec` / DB schema068.
[현재 상태](status.md) · [검증](../evidence/member-policy-runtime-supply-2026-11-08.json) ·
[변환 계약과 소스 시험](member-pod-runtime-policy.md).
첫 배포판과 정상 사용자 GPU·비영 정산 P1은 아직 미완료다.

## 이번 실행만 공식 종결

대상은 deployment `3cb5da31-7371-4dc1-a8aa-bdc92a56d8e8`, group `63adf05f-2fb2-4b8c-a8d1-3e49bb133d77`,
attempt `c7b4f931-2a90-451a-82ab-91823fed389d`다. 과거 종결 사고는 다시 처리하지 않았다.
원래 frame의 긍정적 종료와 S1·현재 신원/boot를 대조하고 기존 공식 사고·custody API/CLI를 사용했다.
원래 실행의 신규 admission을 차단하고 원래 S1 inode만 불변 봉인했다. 실제 쓰기 열기는 EPERM이며 원문은 보존한다.
기존 source 자격으로 노드마다 자기 4KiB 생성·해제·context 종료의 네 기록을 확인했다.
status/replay는 같은 원문을 반환하고 GPU 검사를 재실행하지 않았다. 이 검사는 정상 사용자 계산 수용이 아니다.

사고 `72519ff6-c98c-454c-b4b9-85d54e903c1c`를 별도 기존 플랫폼 관리자 계정의 결정
`b183cf84-e814-42a7-a178-449f63329174`로 원자 종결했다. 별도 계정은 독립된 사람의 심사가 아니다.
해당 GPU 예약2·Credit 보류1,020μC·연결 quota6개만 반환했다. 결정의 선택35테이블 중7개만 변했고28개는 같다.
기존 원장/Credit 경로에 금액0의 `IncidentDisposition` 표지·event·audit·idempotency가 각각1개 추가됐다.
같은 키 재전송의 추가 쓰기는0이며 다른 실행·과거 행은 보존했다. 임의 SQL/timeout 해제나 새 회계기는 없다.
미측정 사용 이력은 Unknown, 운영 손실과 손실 상한은 null이다. 보류1,020μC를 실제 사용량/손실로 간주하지 않는다.
원래 attempt의 영구 retirement와 물리 반환/과거 측정/정상 정산/실행 허가 false는 유지한다.

## 변경 제품의 offline 공급

깨끗한 `a9bb9961`에서 제품 wheel7개·기존 의존 wheel31개를 offline 조립했다.
기존8bce3de6 설치와 비교한986 payload 중 변경 모듈은 sandbox policy와 program fields 두 개뿐이다.
전체 payload를 closure에 묶는 native 설치물3개를 amd64/arm64 각각 빌드했다.
기존 이미지·의존성·uv·파일 모드와 build pin161·upstream1409를 대조했다. 네트워크 다운로드는 없다.
공개 전달물9개와 아키텍처별45자료를 검증했다. 자격·키·DB 자료를 전달물에 포함하지 않았다.

설치 wheel만 사용한 관련18전체파일은 **947수집/947실행/947통과**, 실패/오류/skip/중복0·경고2·345.29초다.
제품 import 위치와986 SHA·고정 소스·새 `/tmp` PG 종료를 확인했다. 제품 소스 bridge와 보존35DB 기동은 없다.
앞선 소스947/신규75와 같은 사례이므로 합산하지 않는다. 이번 신규 시험 추가0, 전체 저장소 수집/회귀는 아직이다.

두 노드의 새 `/var/lib/gpu-platform/runtime-pilot-03531b09c6c9d468f23e804f11f9f67d`에만 설치했다.
기존 승인 hostPID/CAP/AppArmor·RO host root/RW platform parent 범위는 같고 driver/reset/RBAC/서비스/source 회전은 없다.
노드별986파일·45자료·entrypoint27개·제품 import10개와 독립 FIRST를 확인했다.
새 경로에29디렉터리·native journal seed2개·CNI 파일6개만 준비했다. 원래 native FD/S1·GPU·관측·daemon은 시작하지 않았다.
자신의 임시 Pod/NetworkPolicy4개만 UID/RV 조건으로 정리했다. system/trial Pods와 system quota 사용량은0이다.
중앙35테이블은 공식 사고 종결 뒤의 cut과 같고 설치/노드/boot/helper/gateway·route UID/spec은 보존했다.
source119파일(63/56)·이전 설치·과거 S1 봉인과 SQL001..068/lock/원본11/동결45/내구92/보존35DB를 대조했다.

추가 읽기 검사로 이번 group63ad의 S1 SHA/head/marker/불변 봉인도 확인했다.
원래 marker와 공식 custody의 실제 크기는 **노드당12,288바이트·합계24,576바이트**다.
개인 기록기의 합계/개별 크기 혼동과 CPU 예시의 변수 재사용으로 생긴 파일 개수 표시는 원래 기록을 보존하고
별도 읽기 증거로 바로잡았다. 최초 host wrapper 구문 오류는 원격 intent 전에 중단됐으며 완료한 단계는 재실행하지 않았다.
최종 기록기에 뒤늦게 추가된 수집 줄은 최초 프로세스에서 실행되지 않았으므로 추가 원문 검증은 별도 audit로 구분한다.
설치·봉인·GPU·중앙 결정을 이러한 기록 오류 때문에 재전송하지 않았다.

## 다음 개발·시험과 수용 한계

이 공급은 실제 bind/activate/start·GPU 계산·긍정적 종료/차단·비영 usage/release/원장/Credit/claim CAS의 수용이 아니다.
이전 실패 packet/recipe는 바꾸지 않는다. 새 독립 template을 만들 때만
`controller_metadata=gpu-platform-lws-volcano-sandbox-metadata/v1`을 명시하고 준비·해시·publish 이전에 고정한다.
현재 권한/UID·원래 owner·독립 원문/headACK·매 효과의 새 검사를 유지한다.

다음 필수 티켓은 이 설치본의 **새 정상 사용자 실행을 같은 ID의 GPU·비영 중앙 정산까지 완결하는 P1-O2/O3**다.
기존420초 기동/60초 사용/120초 drain·자격1800초/native 최소1500초·최대600초 관측 모델을 현재 설정과 대조한다.
그 뒤 지원 다중노드 학습/LWS/ETA·실패/경쟁/재시작 P1 → 같은 설치의 완전 offline/TLS/분리DB/
migrate→owner bootstrap→check/API·CLI·worker 여정 P2 → 비영 복원/RPO·RTO/고정RC/전체 회귀/runbook P3다.
필수 개인 glue의 공식 도구 통합도 P2에 남는다. 이번 부분 공급을 P2 전체 수용으로 바꾸지 않는다.
선택 기능·종결 사고 반복·불필요한 공급/source/driver 회전으로 범위를 늘리지 않는다.
