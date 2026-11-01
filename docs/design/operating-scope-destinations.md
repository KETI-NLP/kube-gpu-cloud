# 후속 scope의 engine3 CREATE·현재 owner 기반 gateway 복구 준비

2026-11-01 · 기반 `4f51bbcd` · 개발 v0.829 후속 / schema066.
[검증 요약](../evidence/operating-scope-destinations-2026-11-01.json).

## 계약·구현

`scripts/pilot_gateway_scope_destinations.py`에 공개 `prepare`/`execute` CLI를 추가했다.
원래 gateway bundle/hash와 CREATE 원장/header/체인·scope handoff를 검증하고,
기존 canonical renderer가 만든 **engine TLS Secret·GET-only Role·Binding3개**만 선택한다.
같은 키/인증서 bytes·이름·roleRef·gateway SA를 유지하고 같은 프로젝트의 후속 namespace만 바꾼다.
원래 gateway namespace/SA의 CREATE UID와 옛3개의 CREATE 기록도 필요하다.
타 namespace·추가 객체·키 회전·기존 객체 덮어쓰기·일반 create/patch 권한 확대는 없다.

기존 `Installer`의 exclusive writer·불변 원장·현재 권한·dry-run·효과 전 내구 intent·
CREATE/readback·UID/body pin·유실 후 중복 POST 금지 경로를 그대로 재사용한다.
이미 생성된 객체는 원래 UID/내용이 맞아야 재실행에 성공한다.
응답 유실 후 객체가 없으면 임의 재전송하지 않는다. 있으면 원래 session/body를 대조해 회수한다.
새 회계기·상태 권위는 만들지 않는다.

각 효과/재실행에서 기존 분리 DB 역할 `gp_serving_scope_worker`와 원래 CA/SNI/`verify-full`·
실제 SSL/접속 역할을 확인하고, 빌린 모든 UoW를 읽기 전용으로 제한한다.
CA 파일도 매번 재검사한다. 기존 owner snapshot 함수를 통해 현재 승인·만료·새11개 UID/body와
같은 완료 command 계보를 확인한다. 옛 scope는 실제 DB Absent·원래 ownership token/완료 Apply다.
현재 연결 단계는 활성 group/command가 없는 초기 후속 범위만 허용한다.
이는 GPU 실행을 시작하지 않는 연결 단계의 경계이며 CPU 복구용 Credit 양성 gate가 아니다.
완료된 같은 plan의 읽기 재확인으로 revision/head만 증가하는 경우는 허용하고,
승인·정책·소유자·UID·프로젝트 변경이나 revision 역행은 거절한다.
출력 디렉터리 교체·입력/hash/원장/자격 변경도 효과 경계에서 재검사한다.
CLI는 메타데이터/hash만 출력하고 오류의 private 값은 출력하지 않는다.

## 복구 준비 경로 연결

기존 `prepare_pilot_gateway_recovery.py prepare`에 아래 세 인자를 함께 사용하는 선택 경로를 추가했다.

- `--destinations-directory`: 위 CLI의 원래3개 CREATE 원장/계획 디렉터리.
- `--destinations-history-sha256`: 닫힌 원장의 정확한 SHA.
- `--database-url-file`: 같은 분리 역할/CA/SNI의 보호된 접속 파일.

일부 인자만 있으면 거절한다. 기존 인자만 쓰는 경로는 옛 namespace/current 검사를 그대로 유지한다.
후속 경로는 **원래 gateway 원장 + 원래 제품 원장 + 새 engine3 원장**을 읽기 전용으로 고정한다.
현재 DB 승인/owner를 다시 검사하고, 18개 anchor 중3개만 새 CREATE 원장에서 찾는다.
두 번의 현재 peer/UID/template 조회가 같아야 기존 복구 코어로 새 세대 계획을 만든다.
DB/OIDC 주소·Pod UID와 node boot·새 execution namespace만 계약상 갱신한다.
과거 bundle/CREATE 이력·역할 입력·TLS bytes는 덮어쓰지 않는다.
이 준비는 pause/CAS/새 설정 활성화나 runtime/DB 소비자 종료를 수행하지 않는다.
기존 `TLS_handshake=false`와 새 `gateway_TLS_handshake=false`는 gateway 접속 미시험을 뜻하며,
별도의 `DB_verify_full_scope_reads=true`와 구분한다.

## 실제 pilot 결과

같은 R2/인증 `user-25cp2`·세 노드 Ready·후속 namespace UID `a5e8e020…`를 확인했다.
설치된 공식 gpuctl의 전후 GET **10실행/10성공**으로 새 scope **3a782eca/Ready3**,
옛 scope **Absent134**, 정책3·6quota 예약0·Credit 가용1,000,000/held0을 확인했다.
이 수치나 CPU 제어 연결을 물리 GPU 반환/정산으로 해석하지 않는다.

공개 목적지 CLI `prepare→execute→execute replay` **3명령 모두 성공**이다.
새 namespace `gpu-platform-p-13be347a-3a782eca9c7a`에만 아래3개를 생성했다.

- `gateway-engine-tls-e22a4b019832`: immutable Secret / UID `b9567bdb-a80e-4c1d-a464-8c8c620ad986`.
- `gateway-engine-read-e22a4b019832`: Role / UID `6a526d70-c20a-46bd-b0de-9b351f21f3a7`.
- 같은 이름 RoleBinding / UID `f204cd84-ae37-4642-8f65-27b1635a275d`.

지속 CREATE3·DELETE0·CAS0·키 회전0이다. 재실행은 추가 생성0·같은3UID/같은 원장 head다.
새 원장 SHA는 `46bf244694df7f8b0014f168768be90a874bff70c4c8fddd5e215e17756dd687`다.
정상 worker/DB/PVC·옛 설정·Unknown/Credit 수동 변경·GPU 호출은 없다.

공식 GET-only 복구 준비와 offline `verify-plan`도 각각 성공했다.
새 scope의 현재 승인/11UID·새3CREATE·현재 peer를 대조한 계획 SHA는
`cff642f76dd2a2ba008937a3c34999d13074f24fda94e35f67503a61c5359118`이다.
원래 `/tmp` 출력은0700/0600으로 유지하고 backup 마운트에 같은 SHA의 보호된 사본을 보존했다.
사본/저장된 계획은 현재 권위나 원래 디렉터리의 대체물이 아니다.
실제 gateway Pod들은 아직 새 설정으로 전환하지 않았다. gateway TLS/실행/소비자 종료는 미수용이다.

## 로컬 검증·실패 기록·보존

최종 고정4,719파일 SHA에서 **관련7전체파일 270수집/270실행/270통과**다.
신규 목적지26 + 복구 연결5 =31개이며 중복/실패/오류/skip/잔여 임시 PG0·원래 실행 exit0이다.
합성 Kubernetes/owner와 실제 새 `/tmp` PostgreSQL/TLS 읽기 전용 경계를 구분한다.
유실 전/후 재시작·동시 writer·타 UID/권한·철회/만료·활성 명령/group·CA/SNI/역할·
출력 디렉터리 교체/부분 파일·새 원장 훼손·같은 plan revision 증가를 검증했다.
Ruff4파일·mypy2파일(import 추적 제외)·diff 검사를 통과했다.

초기 신규19개는18통과/1실패였다. TEST가 실제 target이 아닌 미사용 복사본을 변조한 문제를 수정했다.
초기 관련 실행은 합성 fixture 둘의 같은 `history` 경로 충돌로 준비 오류5개가 생겼다.
원래 자기 pytest PID/start tick을 확인해 pidfd SIGINT1로 중단했다.
그 **JUnit115개는 부분 실행 기록**이며 실제110통과/준비오류5·잔여 PG0이다.
중단 시 pytest tmp_path StashKey 정리 예외도 보존한다. 이를 전체 수집 수로 보고하지 않는다.
fixture 경로 분리 후 통합5개를 먼저 검증하고 최종7전체파일을 다시 완주했다.
중간26/5·옛33,847은 최종270에 가산하지 않는다. 이번 소스 전체 수집/전수는 수행하지 않았다.

독립 audit **113참조**, SHA `0efb330d8e645a28e717cc266507f5cde5ee18deca577312d8036bbe5fbba600`다.
제품933/3ab·SQL001..066·uv.lock·원본11/동결45·보존35DB·직전164참조·원래 두 원장 SHA를 보존했다.
직전 비공개 bundle 조회/로그 보존 미검증 기록도 유지하며, 이번 비밀 전체 출력/커밋은 없다.

## 다음 필수 개발·시험

**P1-O3/R2:** 이 새3개/원장을 재생성하지 말고 현재 scope 승인/TTL/예산을 재확인한다.
route/catalog의 새 목적지와 consumer spec의 합법적 CAS 계보를 연결하는 공식 live 복구 어댑터/CLI가 다음이다.
실제 gateway CPU/DB 소비자 종료·보존본·pause/policy/resume CAS·완료 CAS/후속 세대·
새 UID 설정 활성화·유실/no resend/정확 replay·현재 catalog 권한을 검증해야 한다.
이후 실제 source/raw/archive/headACK/current/재전송·GPU/LWS·독립 allocation/fence 심사·
기존 중앙 비영 정산/다중노드→동일 설치 P2 공식 여정→P3 장애/복구/고정 RC 전수다.
첫 배포판은 미완료이며 선택 기능으로 종료 조건을 늘리지 않는다.
