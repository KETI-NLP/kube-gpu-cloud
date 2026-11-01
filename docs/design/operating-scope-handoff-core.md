# 같은 프로젝트의 후속 실행영역 연결 코어

2026-11-01 UTC · 기준 `7b39e58d` · v0.829 후속 · schema066.
[검증](../evidence/operating-scope-handoff-core-2026-11-01.json) ·
[직전 복구 준비](operating-gateway-recovery-preparation.md).

## 현재 결과

원래 scope는 실제 API에서 **Absent revision134**, 관리 객체11개도 모두 Absent다.
공식 CLI로 원래 이벤트238개를 빠짐없이 읽어 TTL 회수 요청부터 최종 Absent까지 확인했다.
이전 ObjectUnknown/실패도 보존했다. namespace가 없는 이유를 더 높은 kubeconfig 문제로 되돌리지 않는다.
이는 **논리적 scope 회수 이력**이며 GPU 물리 반환·fence·runtime/DB 소비자 종료의 증거가 아니다.

`scripts/pilot_gateway_scope_handoff.py`와 기존 복구 코어의 선택적 handoff 연결을 구현했다.
같은 tenant/project/cluster·기존 정책을 유지하는 후속 Ready scope의 engine TLS Secret·읽기 Role/Binding
**3개만** 새 namespace로 연결한다. 기존 root bundle/원장/입력·CA/키·gateway UID/역할을 덮어쓰지 않는다.
이번 양성 CREATE→CAS→새 UID binding은 TEST graph다.
실제 새 scope 생성·새 목적지 설정 전달·gateway 전환/활성화·후속 세대 반복 복구는 아직 미완료다.

## 계약·구현

현재 scope API view와 원래 owner descriptor를 기존 domain `render`/`verify_stored_plan`으로 재구성한다.
원래 scope는 Absent이고11개 객체의 원래 관측 UID와 desired SHA가 남아 있어야 한다.
parent의 원래 execution namespace UID도 같은 이력과 일치해야 한다.
후속 scope는 Ready이며 현재 owner snapshot의 revision/event head·Apply descriptor·11개 UID/body가 일치해야 한다.
namespace UID와 ownership token을 재사용하지 않는다.

tenant/project/cluster가 달라지거나 이미지 실행 정책과 연결되는 자원·노드·네트워크/port·Secret/PVC/PV 참조가
원래 scope보다 확대/변경되면 거절한다. 각 scope가 개별적으로 올바르게 렌더돼도 이 경계를 따로 검사한다.
후속 유효기간은 명시된 captured 시각 이후·24시간 이내여야 한다.
이는 계획 재구성 조건이지 과거 captured 시각을 현재 권한으로 사용하는 허가가 아니다.

새 canonical destination은 원래 gateway의 engine TLS Secret·같은 Secret GET-only Role·같은 SA의 RoleBinding뿐이다.
namespace 이외의 body와 TLS 원문은 그대로며 gateway namespace/SA·image·명령/자원·역할 입력은 보존한다.
새 객체는 이후 실제 어댑터가 별도의 기존 create-only journal로 만들고 원래 Created UID/body를 확인해야 한다.
이 JSON만으로 Kube 객체를 채택하거나 새 목적지에 키를 전달해서는 안 된다.

기존 `pilot_gateway_recovery.build`에 `scope_handoff`를 선택적으로 연결했다.
원래 root parent는 그대로 두고 위3개만 옮긴 canonical initial과 현재 anchor를 대조한다.
새 engine TLS UID는 기존 fresh binding/activation 경로로 연결된다.
handoff가 없는 기존 계획의 형식·다섯 CAS·원래 신원/권한·소비자 종료·유실 재전송 금지 경로는 유지한다.
handoff가 있으면 모든 현재성 경계에서 **`api.guard_scope_handoff(value)`**도 호출한다.
일반 기존 어댑터가 이 함수를 구현하지 않았다면 CAS 전에 거절하므로 저장된 snapshot이 새 권한이 되지 않는다.
기존 `cas_step`은 이 추가 guard를 제외하면 AST 동일함을 대조했다.

실제 guard에는 현재 원래 logical closure·새 Ready owner/승인/11객체·원래 CREATE/새3 Created 계보·현재 catalog 권한과
소비자 spec/CAS 계보·예산 상태 재확인이 필요하다.
**예산 조회를 CPU 제어면 복구의 가용 Credit 양성 gate로 확대하지 않는다.**
GPU 입장은 기존 중앙 quota/tenant Credit 규칙을 그대로 따르며 회계 차단이나 Unknown을 우회하지 않는다.
runtime/DB 소비자 종료 양성도 별도 장벽이다. 새 목적지 검증을 통과해도 소비자가 남으면 policy/resume을 거절한다.

## 실제 같은 R2 API/CLI 조회

현재 `user-25cp2`·원래 R2 namespace/Deployment UID/spec·실제 API Pod의 owner/Ready/restart0·933/3ab image와
node UID/boot를 전후 확인했다. 기존 설치의 gpuctl과 TLS CA/SNI를 사용했다.
같은 test issuer/subject/client/audience의 600초 JWT만 stdin→API 자기 tmpfs로 전달하고 정리했다.
Kubernetes 자격은 전달하지 않았으며 DB 자격/직접 SQL은 사용하지 않았다.

scope GET·전체 이벤트·같은 project의 목록/Draft/quota·사용자와 관리자 Credit·현재 허용 정책을 확인했다.
원래 scope 불변 plan SHA `53329e9b…c8023c`와 원래 수용된 catalog owner descriptor를 새 코어로 재렌더링했다.
이벤트 position1..238은 중복/누락0이고 마지막은 Absent다.
실제 프로젝트는 같은 Draft1이며 quota6개 cap GPU2/reserved0·CPU/메모리 예약0이다.
이 수치도 물리 반환 증거는 아니다.

사용자 balance의 `scope=self`, `account_id/available=null`은 개인정보 제한이므로 계정 부재로 해석하지 않는다.
관리자 조회로 원래 계정이 존재하고 11월 부여/가용0·held0·exposure_blocked=false임을 확인했다.
tenant/project 한도는 각각1,000,000 microcredits·revision1·enforcement=true다.

원래 bootstrap과 같은 금액을 같은 project의 **정상 grant API CAS1→2**로 단회 부여했다.
현재 부여/가용은1,000,000·held0이며 tenant/project 한도와 enforcement는 전후 동일하다.
이는 결제 없는 내부 실행 예산 공급이다. 사용량·usage/release 정산이나 과거 Unknown 해제가 아니다.
기존 CreditService의 원자 grant/posting/admin idempotency/audit 경로만 사용했다.

현재 허용 정책도 revision2에서 06:52:24 UTC에 만료됐음을 먼저 GET으로 확인했다.
같은 project/pool의 이미지/architecture·명령·자원·Secret/storage 허용 범위와 ceiling을 유지하며
정상 정책 게시 CAS2→3을 단회 수행했다. 새 만료는 **2026-11-02T07:29:46.695297Z**다.
원래 scope는 여전히 Absent134/기존 만료 그대로이며 quota 예약0도 재확인했다.
이것은 정상 다음 정책 버전이며 원래 scope TTL이나 과거 이력을 수정한 것이 아니다.

공식 CLI **27실행 중25성공/초기 잘못된 limit200 GET2건 InvalidInput 실패**다.
상한100으로 바로잡은 두 페이지는 성공했다. 최초 wrapper의 Pod 이름 KeyError는 exec 전 종료/CLI0실행으로 별도 보존했다.
현재 실제 변경은 **정상 내부 grant1 + 정책 CAS1**이며 Kubernetes 자원/RBAC/Secret/host/GPU 변경0이다.
새 project/tenant·보존35DB·수동 SQL·Unknown/hold/quota 해제·중복 회계기·GPU 계산/관측 원문 변경은 없다.

## 최종 로컬 시험과 보존

고정4,711파일 SHA에서 관련 **8전체파일 266수집/266실행/266통과**다.
신규 handoff38·중복/실패/오류/skip0·원래 실행 exit0·새 `/tmp` PostgreSQL 잔여 PID0이다.
기존 owner/TTL/정책·catalog·복구/조회 코어 회귀를 포함한다.
개별적으로 유효한 다른 정책/tenant/project도 거절하고 원래/새 UID·owner/body·revision·expiry 변조를 거절한다.
TEST 3개 create-only/정확 replay→기존 다섯 CAS/replay0→새 engine TLS UID binding을 검증했다.
handoff guard 부재/철회·소비자 잔존·전/후 응답 유실/no resend도 포함한다.
초기 신규25통과는 이전 소스 중간 증거로 보존하고 최종266에 더하지 않는다.
Ruff check/format3파일·mypy2파일(import 추적 제외)·diff 통과다.
전체33,847은 옛6ead 소스 이력이며 이번 소스 전체 수집/전수는 수행하지 않았다.

제품933/3ab·SQL001..066·uv.lock·원본11/동결45·원래 journal/분리 역할/TLS·보존35DB를 유지했다.
직전 준비 audit26참조를 원래 SHA로 검증했다.
이번 비공개 `operating-scope-handoff-20261101/audit.json`은 **94참조**,
SHA `8f0b4e6c5a183a71464c5d2a1a04d2c10480c3864e0990ee900eb878575a817d`다.

## 다음 필수 구현·실제 시험

1. **P1-O3/R2**의 실제 실행 어댑터/공식 CLI에 이 handoff를 연결한다.
   원래 scope worker의 실제 runtime/DB 소비자 종료와 원래 CAS를 확인한 뒤 정상 owner 경로로 같은 project의 후속 scope를 만든다.
   만료된 원래 scope를 되살리거나 새 project/SQL로 우회하지 않는다. 생성/정리·원래 실패 이력은 분리한다.
2. 후속 Ready owner/현재 승인·기존 정책3/예산·권한·효과 범위를 확인한다.
   새 scope11/필요한 named 권한·canonical route/catalog 목적지와 engine 설정3개의 차이·원래/새 Created 계보를 검증한다.
   scope 준비 시간을 TTL에 소모하지 않도록 실제 적용 직전에 정상 API로 계획한다.
3. 보존본·원래 CREATE/완료 CAS/후속 세대·새 catalog consumer spec의 현재성을 연결하고,
   실제 gateway pause→runtime/DB 소비자 종료→policy/resume→새 UID bind→create-only 설정 활성화/유실/replay를 수용한다.
   TEST callback·단순 snapshot·Pod/API 부재를 장벽 양성으로 삼지 않는다.
4. 단일 소비자 전환 후 실제 source/NRI/raw/archive/headACK/current/유실·재전송·재시작/GPU/LWS/TLS·
   독립 allocation/fence 심사·기존 중앙 비영 원자 정산/다중노드 → 같은 설치의 P2 공식 여정 → P3 장애/복구/runbook/고정RC전수다.
   완료된 RBAC 교체·image/native 설치·새 기준 반복이나 선택 기능 추가0·첫 배포판 미완료다.
