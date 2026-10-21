# P1-O3/R2-A·P2 — pilot 중앙 증거 검증기의 안전 기본값

2026-10-22 / 기준 `44fef6b` / 개발 v0.829 후속 / schema062.
[현재 상태](status.md) · [검증](../evidence/pilot-authority-default-2026-10-22.json).

## 실제 원래 실행과 로컬 결함의 구분

같은 issuer/사용자·loopback TLS GET16으로 원래 group `ccb70706-7b36-4c0e-a22f-82bac690c263`를
읽었다. group은 ApiAbsent·원래 LWS UID 보유/event9이며 meter publisher0·latest usage 없음,
observation link0·settlement0이었다. 배포 ExecutionUnknown revision6/held180µC·charged0·차단과
만료 Ready5·quota6범위2/2는 유지됐다. credit 시각은 `2026-10-21T21:13:56.066581Z`다.
group 전후 값은 같지만 여러 endpoint GET은 원자 스냅샷이나 admission/반환 권위가 아니다.
이0값은 해당 group의 중앙 연결 범위이며 모든 노드의 원문 부재를 증명하지 않는다.

현재 `ServingMetering.snapshot`은 원래 명령의 확정, 두 rank의 종료 사용 보고·관측 graph·독립 source를
요구한다. `recover-object`는 원래 UID의 취소 정리만 수행하며 사용/물리 반환을 복원하지 않는다.
따라서 이 자료만으로 정산 재시도나 현재 source 등록을 과거 복구로 보고하지 않는다.

별도 실제 readonly에서 원래 API Pod UID·Secret UID·mount의 config SHA 일치를 확인했다.
현재 image829는 이미 `serving_authority=postgres-current-head-v1`을 명시한다. 아래 누락 결함이
현재 pilot의 차단 원인이라거나 실제 잘못된 보고가 수용됐다는 주장은 없다. raw Secret/자격·전체 사용자
manifest/argv·관측 원문은 출력·저장하지 않았다. 실제 cluster/DB35/Unknown 변경은 없다.

## 재현과 최소 보정

이전 private loader는 authority 누락/null을 허용했고 `build`는 그대로 `(None,None)` adapter를
조립했다. 그 결과 pilot 설정 실수로 기존 중앙 current-head 검증을 비활성화할 수 있었다.
새 /tmp PostgreSQL·합성 Kubernetes/인증 metadata에서 원래 실행을 정리한 뒤 새 TEST publisher의
서명 보고를 제출해 누락/null 모두200을 받는 실패2를 재현했다. 이는 실제 GPU 권위 시험이 아니다.

생산 변경은 기존 서버 entrypoint 두 곳뿐이다.

- `deployment_config.serving_authority_contract`: pilot의 누락/null은 기존
  `postgres-current-head-v1`로 정규화한다. 새 profile/provider나 설정 opt-in을 추가하지 않는다.
- private `load`와 `main.build`가 같은 순수 선택기를 사용한다. `build`는 issuer/DB 생성 전에 선택을
  검사한다. 미지원 타입/값을 실패 fallback이나 DB pool 생성 뒤의 오류로 처리하지 않는다.
- 명시 local profile의 누락/null fixture 동작은 그대로다. 명시된 기존 provider도 그대로다.
- 기존 Postgres usage/release provider·같은 UoW의 current 등록/epoch/head·독립 증거·현재 권한/CAS·
  불변 이력·원자 회계/감사·심사와 idempotency를 재사용한다. API/SQL/회계기·물리 가드 변경0이다.

최종 누락/null 시험은 같은/다른 key의 보고를 `ServingUsageCandidateIneligible`로 거절하고 전체 table
계수·hold/예약/quota를 보존한다. 모든 loader process·local 호환·미지원 값의 외부 구성 전 거절과
기존 중앙 정산의 긍정/실패·경쟁/재시작·권한 철회·감사 원자성도 회귀했다.

## 시험·offline 설치물·보존

최종 고정 source2107에서 **12파일210 수집·실행·통과(신규46/기존164),630 phase·335.55초·
실패/오류/skip0·경고2·원래 pytest/driver exit0**다. literal ID/JUnit/all phases/원래 PID 종료와
전후 source를 대조했다. 첫 TEST 비UTC 입력 거절4·정상 UTC의 생산 수정 전200 실패2·첫 후보
160통과/fixture Unix socket107byte 경로 실패1은 별도다. 후보와 최종 제품/TEST source는 같으며
최종은 짧은 새 /tmp 경로를 사용했다. 원래 작업을 강제 종료하지 않았다. 정적/OpenAPI5 exit0,
전체 프로젝트 수집/실행0·이전 통과/CLI 호출 합산0이다.

서버 wheel1만 offline 재빌드하고 원래 wheel6개의 SHA를 보존해 전체7/payload867의 RECORD·metadata·
dependency/console27 선언을 현재 source와 대조했다. 기존 공식 설치 검증기로 새 로컬 환경에
wheel7/dependency31을 설치해 CLI27을 실행했다. 네트워크 download·개발 dependency bridge·실제 cluster/
managed DB 접촉·native/image build·host 설치/rollout·RC 수용은 없다. agent/native source와 기존 node
prefix를 바꾸거나 새 서버 wheel을 그 prefix에 덮어쓰지 않았다. 실제 API/worker는 image829다.

생산2/신규TEST1 외2104 source·SQL001..062/uv.lock/원본11/동결45·직전310 봉인을 보존했다.
새 PG pidfile0이며 감사114자료 SHA는
`cd1b518d2581feafa3e07a7b92e25f3dab3593fb8bc423fa0ef6bee11e5e1c43`,
최종 source manifest SHA는 `3d53a9a9565110f7b58c6591b6da0026161aebfce80d53e79151bd66f131928c`다.

## 미완료 조건과 다음 개발·시험

이 보정은 Unknown의 해제·과거 사용/반환 소급 증명이 아니다. 서버 보정의 실제 설치 반영도 남는다.
원래 적격 driver/end/fence·전체 FD-VMA/위임 수명을 통한 중앙 복구 또는 구체 공유 물리 위험 분리와
현재 scope가 필요하다. 단순 source/프로젝트/tenant 변경으로 공유 예산과 물리 위험을 우회하지 않는다.

이후 하나의 원래 live frame에서 signed Begin/Ready→실제 member Create/Start→동일 recorder
source-S1/Raw/archive/headACK·응답 유실/재전송/재시작→같은 사용자 GPU/LWS 비영 중앙 정산·지원 다중노드→
동일 설치P2 공식 사용자/복구→고정P3/RC·RPO/RTO·최종 안정 source 전수를 수용한다. 완료한 node 준비/
OS/ALL·같은 승인·닫힌 owner 시험을 반복하지 않으며 첫 팀 배포판은 미완료다.
