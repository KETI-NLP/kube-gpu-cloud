# Gateway 새 설정 세대의 로컬 복구 코어

2026-11-01 UTC · 기준 commit `863871bd` · v0.829 후속 · schema066.
[검증](../evidence/operating-gateway-recovery-core-2026-11-01.json) ·
[직전 실제 RBAC 교체와 재기동 문제](operating-r2-scoped-access-acceptance.md).

## 구현 범위와 실제 수용의 구분

`scripts/pilot_gateway_recovery.py`에 같은 gateway의 새 설정 세대 계획·내구 CAS 코어·새 Pod 설정 생성 함수를 구현했다.
원래 설정/receipt를 덮어쓰거나 새 Pod에 옛 UID를 넣는 방식은 사용하지 않는다.
이번은 독립적으로 검증 가능한 **로컬 코어**이며 실제 Kubernetes/DB 실행 어댑터·CLI·새 Secret 생성/활성화는 아직 미구현이다.
실제 gateway가 복구됐다고 보고하지 않으며, TEST 어댑터·저장된 계획은 현재 권한이나 물리 반환 증거가 아니다.

계획은 원래 최초 설치 bundle/CREATE 기준에서 시작한다.
이미 복구된 후속 세대를 parent로 잇는 실제 CAS 계보·반복 복구 연결도 후속 통합에서 검증해야 한다.
이 제한을 첫 배포판의 종료 조건 축소로 해석하지 않는다.

## 유지하는 계약

원래 gateway/namespace/node UID·image·frontend·Kubernetes peer·TLS CA/SNI/port·분리 역할 입력을 보존한다.
허용된 계획 차이는 현재 boot ID와 같은 DB/OIDC peer의 현재 UID/주소뿐이다.
이 입력은 선언이며 실제 peer의 소유 관계·TLS·현재 권한은 실행 어댑터가 원래 이력과 대조해야 한다.
코어는 새 자격/DB/역할/회계기·source나 allocation/fence 권위를 만들지 않는다.

새 설정 이름에는 명시적으로 한 번 정한 세대 UUID의 suffix를 넣는다.
Deployment의 image/자원/명령·역할 입력·mount 권한은 그대로 두고 optional 설정 projection의 Secret 이름과 세대 annotation만 바꾼다.
원래 immutable 설정 Secret·입력 Secret·인증서·개인키·cursor는 삭제·변경하지 않는다.

계획 순서는 `pause-api → pause-worker → policy → resume-api → resume-worker`다.
두 pause는 새 설정 projection을 지정하면서 replicas0으로 전환한다.
policy는 기존 NetworkPolicy UID에서 현재 DB/OIDC 주소에 맞는 같은 범위의 spec을 CAS로 갱신한다.
resume은 같은 Deployment UID와 새 projection을 유지하며 replicas1로 전환한다.
policy/resume 전에는 원래 runtime 소비자와 DB 소비자가 실제로 종료됐다는 현재 확인이 필요하다.
Pod/API 부재만으로 이를 구현해서는 안 되며 GPU 물리 반환·fence·Unknown 해제와도 별개다.

## 내구 이력·CAS·재개

기존 `_lock`, `_intent`, private 파일·fsync 도구를 재사용한다.
기존 owner0700 `/tmp` staging 디렉터리 규칙을 유지하며 원래 디렉터리 FD/inode를 보유해 교체를 검사한다.
실제 어댑터에는 삭제되지 않는 별도 보존본과 원래 inode/불변 이력의 연결이 필요하다.
임시 디렉터리를 지우거나 다른 디렉터리를 같은 이름으로 만든 뒤 이력을 채택하지 않는다.

각 단계는 이전 단계의 불변 완료 이력·원래 UID/전체 spec·현재 권한을 확인하고 서버 dry-run 뒤 intent를 fsync한다.
효과 직전 UID/RV/spec와 현재 권한을 다시 검사한다.
replace 후에는 현재 UID/spec/세대 marker를 재조회해야 완료 이력을 쓴다.
같은 완료 단계의 재실행은 CAS0이며, 이미 뒤 단계로 진행한 경우에도 완료된 같은 대상의 후속 spec만 인정한다.

응답 유실 뒤 원래 intent가 있으면 같은 replace를 자동 재전송하지 않는다.
현재 객체가 같은 UID·정확한 desired spec·같은 세대 marker인 경우에만 읽기 재조정으로 완료할 수 있다.
아직 original 상태라면 결과 미확정으로 거절하며 timeout을 재시도·해제 권한으로 바꾸지 않는다.
권한 철회·RV 경쟁·동시 작성자·intent/완료 이력 변조·디렉터리 교체도 실제 효과 전에 거절한다.

## 새 Pod와 설정

기존 최초 설치의 Pod 신원 검사 본문을 `bind_current_pods`로 추출해 그대로 재사용한다.
원래 `current_binding`의 소유권/현재성 guard는 유지했고 나머지 기존 코드·추출 본문은 AST 동일성을 대조했다.
같은 Deployment/ReplicaSet 소유 관계·template·image·단일 비특권 컨테이너·새 Pod UID·restart0 검사는 완화하지 않았다.
원래 retired UID·재시작한 Pod·다른 image/template/owner·추가 Pod는 새 설정을 받을 수 없다.

`fresh_activation`은 새 API Pod UID의 binding과 새 이름의 immutable 설정 두 개를 **생성 계획으로만** 반환한다.
원래 API/worker 역할별 입력 SHA를 보존하고 현재 OIDC 주소와 새 binding만 연결한다.
일반 startup materialize/설정 loader로 역할을 읽을 수 있고 worker에 API 개인키·API DSN·migration DSN이 없음을 로컬 검증했다.
이미 만들어진 runtime 디렉터리의 재사용은 여전히 거절한다.

## 실제 시험 결과

동일 4,703파일 SHA에서 관련 **8전체파일 249수집/249실제 실행/249통과**·중복ID/실패/오류/skip0이다.
7파일217과 별도 최초 설치 준비1파일32의 JUnit ID 합집합을 대조해 중복 없이 집계했다.
두 원래 실행 모두 exit0·source 전후 동일·새 `/tmp` PostgreSQL 잔여 PID 파일0이다.
새 복구 시험은 **44개**이며 기존 gateway bundle/프로세스/network/catalog/route 생성·정리·prepare CLI 회귀를 포함한다.

같은 계획의 다섯 CAS/replay0·전/후 응답 유실·권한 철회·소비자 잔존·RV/디렉터리 경쟁·동시 잠금·이력 변조·
새 UID 설정/역할 로딩·retired/restart/image/template/owner 거절을 시험했다.
Kubernetes 효과와 소비자 종료 양성은 TEST이며 실제 클러스터·GPU 수용이 아니다.
초기76통과·별도3통과/40 deselected는 수정 전 중간 증거로 보존하며 최종249에 더하지 않았다.
Ruff check/format3파일·mypy2파일(import 추적 제외)·diff 검사를 통과했다.

전체 **33,847 통과는 이전6ead2f77 소스 이력**이다. 현재 수정 소스의 전체 수집/전수 실행은 이번에 하지 않았다.
첫 배포판 RC 소스가 안정화되면 전체 회귀를 별도로 수행한다.
제품933/3ab·SQL001..066·uv.lock·원본11/동결45·보존35DB를 유지했다.
이번 실제 cluster/DB/RBAC/Secret/host/GPU/Unknown/Credit 변경0이다.
비공개 `operating-gateway-recovery-core-20261101/audit.json`의 **19참조**와 직전 실제113참조를 보존·검증했다.
audit SHA는 `c031625647469c9940c81af45a5201f589324ab7806397c5b655272b509c2e79`다.

## 다음 필수 구현·시험

1. 같은 원래 설치의 CREATE/완료 CAS 계보와 현재 namespace/SA/Deployment·node/boot·DB/OIDC의 소유 관계/TLS·권한을 검증하는 실제 어댑터/공식 CLI를 연결한다.
   후속 세대 parent·부분 적용·원래 잠금/비공개 보존본·반복 복구를 포함한다. 단순 JSON 양성이나 TEST 어댑터로 대체하지 않는다.
2. 원래 runtime 및 DB 소비자의 현재 종료 확인을 구현한다. API-zero와 구분하고, 새 immutable 설정은 기존 create-only journal로 생성·재개/검증한다.
   새 소비자 spec을 원래 catalog의 현재성·합법적인 CAS 계보와 연결하며 기존 spec 검사를 끄지 않는다.
3. 실제 적용 직전 scope의 만료/승인/상태·현재 예산과 영향을 다시 확인한다. 만료를 임의 연장하거나 새 프로젝트/SQL로 우회하지 않는다.
   같은 gateway에서 실제 pause→현재 종료 확인→policy/resume→새 UID bind→설정 생성/활성화·TLS/역할·정확 replay를 수용한다.
4. **P1-O3/R2** 예약 전 단일 소비자 전환·실제 NRI/source/raw/archive/headACK/current/유실·재전송·재시작/GPU/LWS/TLS·
   독립 심사·기존 비영 원자 정산/다중노드 → 동일P2 공식 여정 → P3 장애/복구/runbook/RC를 마친다.
   선택 기능 확대0·첫 배포판 미완료다.
