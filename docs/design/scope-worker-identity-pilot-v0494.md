# v0.494 — 원래 worker GET-only 신원 실제 설치·UID 철회·재설치 수용

기준 `d9f9c86` / v0.493 / schema062다. 기존 pilot 보존·독립 신규 설치 수용 기준과 전체 P1/P2/P3 목표를 유지한다.
사용자가 `kube-system GET-only ClusterRole/Binding 2개 생성·원래 UID 철회·재설치·최종 보존`을 명시 승인했다.
v493의 구체적 승인 미확인 차단은 이 범위에서 해소됐다. 동일 승인 대상·권한·영향 범위의 단계마다 다시 질문하지 않는다.
다른 대상이나 권한 확대는 이 승인을 자동 상속하지 않고 현재 환경·영향·기존 승인과 대조한다.

## 기존 공식 계약 그대로 실제 적용

[v493 공식 CLI/계약](scope-worker-identity-v0493.md)의 `prepare/execute/verify/revoke`를 사용했다.
제품 코드·시험·SQL001..062·uv.lock·server/agent/native·중앙 usage/release/원장/Credit 변경0이다.
owner kubeconfig를 worker/Secret/DB에 복사하거나 token/body를 출력하지 않았다.

- product namespace: `gpu-platform-pilot-release-v0457`, UID `d3d9de5e-9e19-42fb-97f1-72c7bd901433`.
- 기존 SA: `gpu-platform-scope-provisioner`; 기존 Deployment/Pod/image455를 그대로 사용했다.
- 두 객체 이름: `gp-scope-identity-d3d9de5e9e1942fb97f172c7bd901433`.
- ClusterRole의 유일한 rule: core `namespaces`, `resourceNames=[kube-system]`, `verbs=[get]`.
  ClusterRoleBinding subject는 위 namespace의 기존 SA 하나다.
- namespace CREATE/DELETE·Secret·node·Pod GET·bind/escalate·wildcard·aggregation·실행/GPU 권한을 추가하지 않았다.

실행 전/각 단계에서 원래 cluster/owner·제품 namespace/SA/Deployment UID/spec/Ready1을 재검사했다.
과거 private 첫 plan의 bytes/digest를 유지하고 공식 execute로 두 객체를 생성했다(POST2/DELETE0).
완료 receipt 재개는 GET-only·POST0/DELETE0이었다. 원래 설치 worker의 native TLS 조회는 GET200이다.
원래 두 UID를 binding→role 순서의 DeleteOptions UID precondition으로 철회하고 두 path 부재·worker GET403을 확인했다.
첫 plan/pin/receipt/revoked 원문은 보존했다. 첫 plan을 되살리는 대신 새로운 명시 plan/nonce로 같은 최소 정책을 준비했다.
재설치 POST2/DELETE0·새 UID 두 개·worker GET200을 확인하고 최종 두 객체를 보존했다.
최종 완료 receipt 재개도 POST0/DELETE0이며 공식 verify는 역사적 receipt 검증일 뿐 현재 authorization/lease가 아니다.

| 실제 단계 | 원래 worker native TLS | 정책 경계 |
| --- | --- | --- |
| v493 설치 전 | 403 | 금지5 |
| 첫 공식 설치 | 200, cluster UID 일치 | 금지5 유지 |
| 원래 UID 철회 후 | 403 | 금지5 유지 |
| 새 plan 재설치·최종 보존 | 200, cluster UID 일치 | 금지5 유지 |

금지5는 SelfSubjectAccessReview의 namespace DELETE/CREATE·Secret/node/Pod GET 거절이다.
금지 리소스를 실제 생성/삭제한 시험은 아니다. 네 단계의 원래 worker Pod UID가 동일하다.
RBAC 부재·receipt·403/200을 allocation/fence/물리 GPU 반환·Unknown/Credit/slot 해제 권위로 사용하지 않았다.
이번 실제 DB 접속·worker.once·scope/source/host/GPU 변경0이다.

## 시험·보존·증거 수준

관련6파일 **117 수집/실행/통과**(identity 기존24 포함·신규0·186.03초·fail/error/skip0·경고2)다.
전체522파일 **14,227 수집만/전수 실행0**이다. 새 `/tmp` PostgreSQL만 사용·종료 후 fixture parent empty다.
응답 유실/경쟁/원래 UID 교체/재생성/철회 후 되살림 거절은 기존 TEST Kubernetes/private 파일 회귀다.
실제 수용은 원래 TLS/정책 경계·공식 UID 철회·새 명시 재설치·완료 receipt 멱등 재개다. 실제 장애 주입/GPU/LWS 정산을 시험했다고 표시하지 않는다.
제품4 UID/spec/Ready1·원래 node UID/boot/helper·기존 pilot8 full hash를 전후 대조했다.
source1435/native70·SQL/lock63·원본11/frozen45·역사 receipt/journal·v493 공개 SHA 및 private33 원문을 보존했다.
private `/tmp/gp494.1eLgrKJ4`와 첫 `/tmp/gp493.6aG2DEN7/identity-first`의 새 pin/receipt/revoked를 보존한다.
[공개 검증](../evidence/scope-worker-identity-pilot-v0494-2026-10-09.json)이 원문 SHA·실제 UID·시험 수집/실행을 구분한다.

## 다음 필수 티켓

P1-O3: launch-ready 같은 project의 정상 scope를 기존 owner로 최초 구성하고 v492 이름 한정 GET/DELETE의 실제 worker 관측/UID 정리를 수용한다.
fresh held original FD·공식 native startup/whole route/RuntimeClass·양 arch CNI/NP와 필요한 현재 host 영향/backup/rollback을 대조한다.
추가 SETPCAP/NET_ADMIN/NET_RAW는 이 GET-only 승인에 포함되지 않았고 이번 적용0이다. 기존 SYS/mount 승인은 재질문하지 않는다.
지원 GPU·독립 raw/archive/head-ACK/재전송/current/철회·물리 반환→같은 사용자 LWS 비영 기존 중앙 정산/Credit/claim·멀티노드가 남았다.
같은 설치 P2 사용자 여정·P3 배포/복구/RC·최종 전체 회귀도 남았다.
이번 완료된 identity 수용/설치/source CAS/옛 scope 회수를 다음 작업으로 반복하지 않는다. 첫 배포판 미완료·목표 축소/선택 기능/완성 날짜 추정0이다.
