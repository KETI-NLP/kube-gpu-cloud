# 실제 gateway 복구·새 UID 활성화·후속 범위 접근 수용

완료된 유지보수에서 같은 설치의 현재 이미지로 복귀하는 후속 절차는
[완료된 gateway 유지보수의 같은 설치 복귀](completed-gateway-maintenance-resume.md)를 따른다.
아래는 2026-11-01 첫 복구 세대의 검증 이력이다.

2026-11-01 · 기반 `940d7956` · v0.829 후속 / schema066.
[검증 요약](../evidence/operating-live-gateway-recovery-2026-11-01.json).

## 계약·구현

`scripts/run_pilot_gateway_recovery.py`에 실제 `prepare` / `step` / `seal` CLI를 구현했다.
원래 gateway·제품·후속 engine3 CREATE 원장을 읽기 전용 SHA/header/체인/공유 잠금으로 고정한다.
원래 `/tmp` 디렉터리·현재 자격·cluster/node UID와 boot·DB/OIDC owner/PVC/주소·현재 scope의
승인/만료/11개 UID/body를 효과마다 재검사한다. 원래 CREATE marker와 현재 spec이 원래 값 또는
내구 intent로 설명되는 값이어야 한다. 기존 코어의 exclusive writer·UID/RV CAS·fsync intent·
불변 완료 이력·응답 유실 시 자동 재전송 금지·정확 replay를 그대로 사용한다.

순서는 `pause-api → pause-worker → policy → resume-api → resume-worker`다.
권한/UID/승인 변경·소비자 잔존·불명확한 효과는 다음 변경 전에 거절한다.
기존 TLS/역할/Secret·중앙 usage/release·원장·Credit 경로는 대체하지 않는다.
CPU 제어면 복구에 GPU 반환이나 가용 Credit 양성 gate를 추가하지 않는다.

`scripts/pilot_gateway_cpu.py`는 기존 승인 toolkit helper의 hostPID/read-only host root에서
공개 코드만 stdin으로 메모리 실행한다. 설치·신호·BPF·GPU·host 설정 변경은 없다.
정확한 CPU-only template/image/owner·host root/user/PID namespace/proc 가시성·CRI RuntimeReady·
같은 boot 아래 전체 `/proc` cgroup census 두 번에서 대상 Pod UID의 프로세스가 없어야 한다.
API404나 Pod 종료를 대체 증거로 쓰지 않는다. 이 신뢰된 CPU 제어면 확인은 악의적 사용자/GPU의
물리 반환·fence·재실행 차단·회계 권위가 아니다.

원래 API/worker DB 역할 각각의 CA/SNI/실제 SSL/`verify-full`을 확인하고 매번 새 READ ONLY
transaction에서 자기 역할/퇴역 Pod IP의 연결만 조회한다. 다른 역할의 가려진 통계를 0으로
해석하거나 중앙 API/worker의 정상 연결을 중지하지 않는다. 진단 연결은 같은 CLI session이
끝날 때까지 유지한다. scope/catalog도 원래 분리 역할 읽기 전용 연결을 재사용한다.

## catalog·새 설정

소비자 spec hash 검사는 완화하지 않았다. CAS5 완료 후 최종 Deployment spec을 기존 renderer/catalog로
정상 pin하고 같은 정책의 후속 실행 namespace용 RBAC10개만 설치한다.
`seal --catalog-directory`는 완료 CAS·현재 catalog의 scope/namespace/subject/소비자 UID/spec·
원래 receipt의 권한10 UID/body를 확인한다. 기존 catalog `current`/`owned`·GET-only transport를
같은 읽기 전용 DB에 연결해 각 설정 효과 전에 재검사한다.
기존 `fresh_activation`의 새 Pod UID/ReplicaSet/Deployment/template/image/restart0 검사를 유지하고,
원래 `Installer`로 immutable 설정2개만 생성한다. 기존 설정/키/receipt는 덮어쓰지 않는다.
부분 CREATE/유실은 같은 intent와 실제 UID/body로만 회수하며 사라진 객체에 재전송하지 않는다.

현재 CLI는 **준비된 첫 복구 세대**를 다룬다. 이미 활성화된 세대의 반복 복구/후속 세대 계보는
P3 장애 복구 수용에서 추가 검증해야 하며 이번 결과로 일반 복구 전체를 완료 처리하지 않는다.

## 실제 pilot 결과

현재 `user-25cp2` 인증·세 노드 Ready·W1 같은 UID/boot·SSH 정상이다.
앞선 연결 장애의 근본 원인/전원 조작은 이번에 규명하거나 수행하지 않았다.
같은 R2/프로젝트·후속 scope `3a782eca/Ready3`에서 실제 CAS5·완료 재검증 추가 CAS0이다.
기존 대상 CPU 프로세스2 관측 후 완전 census 두 번의 종료0·원래 두 DB 역할의 대상 연결0을 확인했다.
후속 scoped POST10/current replay POST0·같은 UID를 검증했고, 옛 미사용10 중 남은8만 원래 UID로
DELETE·2개 이미 부재·철회 replay DELETE0이다.

새 설정 CREATE2 → 정확 replay 추가0/같은 UID다.

- API Pod `283e1694-2c31-4e70-82ef-338ec81df504` / 설정 UID `20aa9a34-5b7e-479a-873f-dd8c9e09ce9d`.
- worker Pod `168faa36-ddbe-4813-ae5f-293b7f1f9e31` / 설정 UID `1ee71346-d063-4ae1-82c0-fabc23a14914`.

두 Pod restart0·실제 서버 child 각각1·자기 역할 DSN만 존재·worker API key/cursor 부재다.
옛 권한 철회 후에도 자기 projected 자격 SSR2·SSAR4허용/8거절·현재 gateway 계약 검사가 통과했다.
Rancher `--as`를 증거로 쓰지 않았다. worker→API TCP timeout도 별도 관측했다.
설치된 공식 CLI GET5/5·Draft1/Ready scope·quota 예약0·Credit held0이다.
NodePort31444 TLS/health200·무인증401·사용자200·잘못된 CA/이름 TLS 거절을 확인했다.
중앙 원래 user-worker는 계속 replica1이므로 **GPU/사용자 명령은 아직 발행하지 않는다**.

## 실패·운영 복구 기록

첫 policy 시도는 API 진단 TLS 연결 종료 때 kubectl port-forward가 peer reset으로 끝나 worker
접속에서 실패했다. policy intent/효과0을 확인했다. 두 진단 연결을 함께 유지하면 두 역할 모두
성공했다. 첫 seal도 별도 catalog pool 종료가 공유 전송을 끊었다. 원래 읽기 전용 풀과 기존
catalog current 함수를 재사용해 보정했다. 역할/비밀번호 변경·권한/기한 완화는 하지 않았다.

첫 seal의 frame/원장은 Session1·CREATE intent0/Created0·실제 설정2 부재였다.
원래 잠금/체인/SHA 아래 그 미발행 후보를 `unissued-first-candidate`에 그대로 보존했다.
발행 이력을 삭제/덮어쓰거나 사본을 현재 권위로 채택하지 않았다.
대기시간이 지난 **미활성 CPU Pod2만 정확한 UID 조건으로 교체**하고 추가 실제 CPU census/원래
역할 DB 종료0 후 새 restart0 Pod에 발행했다. Pod 데이터/PVC 삭제0·Deployment가 대체 Pod를 생성했다.
이 운영자 절차를 발행된 설정의 자동 세대 전환 기능으로 보고하지 않는다.

worker는 기본 Kubernetes Ready가 실제 config/서버 child보다 먼저 true일 수 있다.
첫 교체 전 Ready 단정과 첫 worker 검사 실패는 변경/수용 전 거절로 보존했다.
최종에는 같은 UID/restart0에서 config와 child1을 따로 확인했다.
별도 offline verify CLI의 불필요 kubeconfig 인자 오류1은 올바른 함수 인자로 검증했다.
두 번째 검증 wrapper는 모든 검사/결과 저장 후 마지막 출력 파일명에서 실패했다.
독립 도구로 저장된 CLI/권한/TLS 결과와 현재 UID를 재확인했으며 wrapper 전체 성공으로 바꾸지 않았다.

## 로컬 검증·보존

최종 같은4,725파일 SHA에서 관련8전체파일 **292수집/292실행/292통과**·신규55다.
실패/오류/skip/중복/잔여 임시 PG0·원래 실행 exit0·Ruff4/format4·mypy2(import 추적 제외)다.
CPU visibility/boot/CRI/잔존·원래 역할 TLS/CA/SNI/read-only·권한/원장/UID/spec 변경·CAS5·
유실/no resend·미완료 CAS·새 Pod/재시작/frame 거절·설정 CREATE/replay·catalog UID/권한/
철회/receipt/plan 변경·GET-only를 검증했다. Kubernetes는 합성, 로컬 DB는 새 `/tmp` PG/TLS다.

초기30통과/5실패는 TEST subject 누락, sandbox 두 실행30·40통과/각 PG 준비오류5는 보존한다.
소켓 허용 환경의 중간45와 빠른10/9는 별도 결과다. 중간 관련282·283은 pytest 전부 통과했지만
실행 중 소스가 바뀌어 고정 소스 수용에서 제외했다. 이들을 최종292에 더하지 않는다.
현재 프로젝트 전체 수집/전수는 수행하지 않았다. 옛33,847은 `6ead2f77` 이력이다.

독립 audit293참조 SHA `05bc2d9735f17d081ef81004560c8ade011ec400a3cde7d0a45a2a1a3a2b45e1`.
원래 `/tmp`와 미발행 후보를 유지하고 backup 마운트에18파일을 같은 SHA/0700/0600으로 보존했다.
사본은 현재 권위/원래 디렉터리 대체물이 아니다. 자기 TLS DSN/CA/forward는 정리했다.
제품933/3ab·SQL001..066·uv.lock·원본11/동결45·보존35DB·원래 원장3개/직전113참조 유지다.
과거 비공개 bundle 조회/로그 보존 한계도 기록에 유지하며 이번 비밀 출력/커밋은 없다.

## 다음 필수 개발·시험

**P1-O3/R2:** 현재 승인/TTL/예산/source/boot → 원래 중앙 user-worker의 실제 runtime/DB 종료·
UID/RV CAS handoff·단일 소비자 → 실제 NRI/raw/archive/headACK/current/유실·재전송·재시작/
사용자 LWS/GPU·독립 allocation/fence·기존 중앙 비영 원자 정산·다중노드다.
이후 동일P2 offline 설치물/API·CLI·worker 여정, P3 활성 세대 장애/복구/runbook/고정RC전수다.
완료 scope/engine3/권한·첫 복구 세대를 반복하거나 선택 기능으로 종료 조건을 늘리지 않는다.
GPU 반환/fence·Unknown/Credit 해제·실제 정산·첫 배포판 완료는 이번에 주장하지 않는다.
