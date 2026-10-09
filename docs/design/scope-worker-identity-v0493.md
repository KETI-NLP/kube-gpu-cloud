# v0.493 — scope 생성 전 최소 worker 신원 bootstrap·원래 UID 철회

기준 `8929ae0` / v0.492 / schema062·독립 신규 설치/기존 pilot 보존 기준이다.
scope가 만료되지 않도록 GPU launch 준비 전에 새 scope를 만들지 않는다.
최초 신원 조회에는 scope가 필요 없으므로 원래 scope-worker SA의 `kube-system` GET만 먼저 준비한다.
서버·agent/native·capsule·SQL·lock·중앙 usage/release/원장/Credit을 변경하지 않는다.

## 공식 계약·구현

`scripts/scope_worker_identity.py`는 기존 private 파일/owner UDS proxy를 재사용한다.
`prepare → execute → verify`, 원래 UID의 `revoke`를 공식 운영자 CLI로 제공한다.

- cluster UID·현재 owner subject·제품 namespace/SA/Deployment의 명시 UID·Deployment spec/SA를 전후 및 각 생성 전에 재검사한다.
- private0700 디렉터리에 plan/원래 pin/receipt를 O_EXCL·file와 directory fsync로 보존한다.
  plan은 임의 객체 경로·권한이 아니라 고정된 두 정책 객체로 재구성/검증된다.
- namespace UID 전체로 이름을 구분한 ClusterRole/Binding2·SA subject 하나·`namespaces/kube-system/get` 하나다.
  CREATE/DELETE/Secret/Pod/node/GPU·bind/escalate/aggregation/wildcard·scope lifecycle/native/회계 권한을 주지 않는다.
- 생성 응답 유실 시 같은 private plan의 nonce/정확 policy를 GET해 복구한다. 원래 UID가 이미 고정된 객체가 사라졌다면 재생성하지 않는다.
  다른 nonce/policy·aggregation·UID 교체는 채택하지 않는다. 완료 receipt 재실행은 GET-only다.
- `verify`는 역사적 private receipt 확인일 뿐 현재 권한/lease가 아니다. pin 누락을 재생성하지 않는다.
  `revoke`는 binding→role의 원래 고정 UID만 삭제하며, 같은 UID의 policy가 변조됐어도 철회할 수 있다.
  DELETE 응답 유실은 GET 부재로 RBAC 삭제만 확인한다. GPU 반환이나 Credit 해제 증거가 아니다.
  revocation frame 이후 execute로 되살리지 않는다. 새 명시적 준비는 새 plan/nonce/원문이며 과거 파일을 덮어쓰지 않는다.

```sh
python scripts/scope_worker_identity.py prepare \
  --directory /tmp/private-worker-identity --kubeconfig /tmp/private-kubeconfig \
  --namespace gpu-platform-pilot-release-v0457 \
  --namespace-uid <현재-namespace-UID> --service-account-uid <현재-SA-UID> \
  --deployment-uid <현재-Deployment-UID> --cluster-uid <현재-cluster-UID> \
  --subject <현재-owner-subject>
python scripts/scope_worker_identity.py execute \
  --directory /tmp/private-worker-identity --kubeconfig /tmp/private-kubeconfig
python scripts/scope_worker_identity.py verify --directory /tmp/private-worker-identity
python scripts/scope_worker_identity.py revoke \
  --directory /tmp/private-worker-identity --kubeconfig /tmp/private-kubeconfig
```

execute/revoke는 실제 RBAC 변경이므로 대상·권한 영향과 구체적 승인을 대조한다.
owner 자격은 Pod/Secret/DB에 복사하지 않는다. 준비/verify 및 worker TLS 검사에는 DB 접근이 없다.

## 이번 실제 수준·차단

현재 환경의 원래 UID/boot/helper·제품4 UID/spec/Ready1·worker SA·기존 pilot8 full hash를 GET-only로 확인했다.
원래 설치 image455 worker의 native TLS 클라이언트로 `kube-system` GET403 및
SelfSubjectAccessReview에서 namespace CREATE/DELETE·Secret·node·Pod GET 거절5개를 확인했다.
이는 자기 권한 조회이지 실제 금지 리소스 생성/삭제 시도가 아니다. DB/worker.once0다.
공식 prepare를 실제 owner/cluster/worker UID에 실행하고 두 객체의 server dry-run을 수용했다.
kubectl은 JSON 두 개를 연속 출력해 처음 List 예상 parser가 실패했다. server exit0 원문을 로컬 재검토했으며 외부 dry-run 재실행0이다.

실제 execute는 자동 안전검토가 **영속 ClusterRole/Binding 부여의 구체적 승인 미확인**으로 실행 전에 거절했다.
우회·다른 실행 경로·재시도0·Role/Binding 두 이름의 GET404·실제 생성0을 다시 확인했다.
별도 승인 질문은 해당 product SA/GET-only2·원래 UID 철회/동일 최소 권한 재설치·최종2보존 범위다.
최소 권한이라도 영속적 worker 권한 경계 변경이므로 설치 일반 승인만으로 강행하지 않는다.
실제403 해결/철회·재설치/worker 관측 수용은 미완료이며 추가 SETPCAP/NET·host 변경도 적용하지 않았다.

## 시험·보존·다음

관련6파일 **117 수집/실행/통과**·신규24·186.84초·fail/error/skip0·경고2다.
전체522파일 **14,227 수집만/전수 실행0**·새 /tmp PG 종료/parent empty다.
새 identity 시험은 TEST Kubernetes·private 파일·경쟁/실패/재시작이며 실제 RBAC authorization 수용이 아니다.
처음 missing pin 시험은 FileNotFoundError를 예상했으나 기존 private reader가 ValueError로 감싸 거절했다.
원래 JUnit의1실패/23통과를 보존하고 기대값만 맞췄다. 제품 guard 완화/초기 통과 중복 가산0이다.
다른 source1433/native70·SQL/lock63·원본11/frozen45·역사 서명·직전 private26 SHA를 보존했다.
private `/tmp/gp493.6aG2DEN7`와 [공개 검증](../evidence/scope-worker-identity-v0493-2026-10-09.json)을 참조한다.

다음은 이 정확한 승인 응답 이후 공식 execute→original worker TLS GET200/거절 유지→원래 UID revoke/403→동일 최소 권한 재설치 수용이다.
그 뒤 launch 준비가 된 같은 project 정상 scope의 owner 최초 구성·v492 named reconcile 권한/worker lifetime 수용,
fresh held original FD/native startup/whole route/RuntimeClass/양 arch CNI·지원 GPU/독립 source/사용자 LWS 비영 기존 정산·멀티노드,
동일 설치 P2 사용자 여정·P3 배포/복구/RC·최종 전체 회귀를 완료해야 한다.
이미 완료한 설치/source CAS/만료 scope 회수/로컬 CLI를 반복하지 않는다. 첫 배포판 미완료·목표 축소/선택 기능/완성 날짜 추정0이다.
