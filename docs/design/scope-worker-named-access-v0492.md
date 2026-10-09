# v0.492 — owner 최초 구성과 scope-worker의 이름 한정 관측·정리

기준 `d9a307f` / v0.491 / schema062다. 기존 pilot 보존·독립 신규 설치 수용 기준을 유지한다.
기존 scope 회수와 source CAS는 반복하지 않는다. 이번 변경은 공식 operator CLI와 로컬 시험이며
서버·agent·설치 capsule·native·SQL·uv.lock·회계 경로를 바꾸지 않는다.

## 계약과 구현

신규 설치의 scope-worker SA는 존재하지만 RBAC가 설치되지 않아 원래 TLS cluster 신원 GET가403이었다.
광범위 CREATE를 worker에 추가하지 않고 다음 역할을 분리한다.

1. 현재 API 승인/CAS로 계획한 scope를 기존 owner `prepare → execute → verify`가 최초 구성한다.
2. 같은 공식 CLI의 `worker-access`가 완료된 Apply/Ready, 현재 승인자·TTL·불변 계획과
   원래 11개 object UID/desired projection을 다시 검사한다. cluster UID와 별도 제품 namespace/SA/Deployment의
   명시 UID를 확인하고 subject·Deployment spec·현재 DB를 마지막에 재검사한다.
3. 원래 owner 디렉터리에 private0600/O_EXCL/fsync `worker-access.json`을 생성한다.
   ClusterRole/Binding와 scope 내부 Role/Binding 4개이며 scope ID로 이름을 구분한다.
   이는 권한 설치나 lease가 아니다. 실제 적용 전 현재 입력/영향과 충돌·기존 UID를 다시 확인해야 한다.

규칙은 고정 11개 리소스의 정확한 resourceNames와 GET/DELETE뿐이다.
cluster 신원 `kube-system`은 별도의 GET-only 규칙이며 DELETE 목록에 섞지 않는다.
subject는 지정한 제품 namespace의 `gpu-platform-scope-provisioner` 하나다.
CREATE/LIST/watch/PATCH/bind/escalate/wildcard/Secret/Pod/GPU/native/사용자 LWS 권한을 추가하지 않는다.
RBAC의 이름 제한은 UID fence가 아니므로 실제 DELETE는 기존 worker의 현재 권한·CAS·ownership·UID precondition을 유지한다.
Kubernetes는 top-level CREATE를 resourceNames로 제한하지 못하고 role 생성과 binding에 추가 권한 검사를 한다.
따라서 이름 한정 정책으로 최초 생성도 가능하다고 주장하지 않는다.
[공식 RBAC 계약](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)을 기준으로 한다.

예시는 기존 owner 완료 디렉터리에서 아래 명령이다. 경로는 private 실제 파일을 사용하며 비밀 내용은 출력하지 않는다.

```sh
python scripts/run_release_pilot_scope_operator.py worker-access \
  --directory /tmp/private-owner-completed \
  --kubeconfig /tmp/private-kubeconfig --database-url-file /tmp/private-db-url \
  --worker-namespace gpu-platform-pilot-release-v0457 \
  --worker-namespace-uid <현재-namespace-UID> \
  --worker-service-account-uid <현재-SA-UID> \
  --worker-deployment-uid <현재-Deployment-UID>
```

명령은 GET/SELECT만 수행하고 API 승인/DB command/RBAC를 만들거나 변경하지 않는다.
만료·철회·superseding command·object 변조·worker UID/spec/subject 변경 시 출력 없이 거절한다.
재실행은 원래 권한 파일을 덮어쓰지 않는다. owner plan/receipt도 보존한다.
동일 설치의 실제 binding 적용·UID 기록·철회/정리 수용은 다음 실제 단계이며 자동 apply는 없다.

## 시험 및 남은 수용

관련5파일 **93 수집/실행/통과**·신규26·187.65초·fail/error/skip0·경고2다.
전체521파일 **14,203 수집만/전수 실행0**·fresh PG 종료/parent empty다.
초기91 통과는 최종93에 중복 가산하지 않는다. 초기 개발 환경/파일명 오류·mypy annotation2와
GET-only timestamp snapshot 비교 오류는 private 기록에 보존·제품 보안 guard 완화 없이 교정했다.
private `/tmp/gp492.jphadsM2`의 고정 SHA 원문과 [공개 검증](../evidence/scope-worker-named-access-v0492-2026-10-09.json)을 참조한다.
새 `/tmp` PostgreSQL과 TEST Kubernetes/RBAC 모델로 정책·현재성·실패·DELETE 응답 유실/worker 재시작을 검증한다.
TEST 모델은 실제 Kubernetes authorization/NetworkPolicy/GPU 수용 증거가 아니다.
현재 cluster 조회는 GET-only이며 실제 RBAC·새 scope·host 변경은 하지 않는다.

다음은 같은 project의 정상 scope 최초 구성 → 실제 명시 UID 대상의 이름 한정 권한 적용/worker TLS 관측·정리 수용이다.
이어 승인 범위를 대조한 native startup/whole route/양 arch CNI·RuntimeClass와 실제 GPU/source/사용자 LWS 비영 기존 정산·멀티노드,
같은 설치 P2 사용자 여정·P3 복구/배포/RC·최종 전체 회귀를 완료해야 한다.
현재 source 등록/파일 출력/Pod 종료/404를 물리 반환·fence·Unknown/Credit/slot 해제 권한으로 해석하지 않는다.
첫 배포판 미완료이며 근거 없는 완료율·완성 날짜를 지정하지 않는다.
