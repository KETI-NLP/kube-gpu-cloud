# v0.237 pilot route transport and least-privilege authority lifecycle

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-pilot-route-authority-v0237-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 구현 범위

pilot bundle은 API·user-serving worker·scope worker가 Kubernetes API에 도달할 수 있도록 현재 Service와 EndpointSlice의
IP/port를 고정한 `allow-route-kubernetes-api` NetworkPolicy를 렌더링한다. route token materializer는 Rancher
kubeconfig CA를 재사용하지 않고 각 namespace의 `kube-root-ca.crt` projection을 token과 함께 memory volume으로 원자
교체한다. token은 mode0600, CA는 mode0644이며 둘 다 제품 UID/GID10001 소유다.

`update_release_pilot_route_transport.py`는 namespace, route ServiceAccount, `kube-root-ca.crt` ConfigMap,
Kubernetes Service, EndpointSlice와 기존 Secret의 UID/resourceVersion을 다시 대조한다. `cluster-ca.pem`,
`serving-catalog.json`, `scope-provisioner.json` 세 값만 CAS replace하고 DB CA·모든 DSN·OIDC/API/release 입력은 byte 보존한다.
비밀 값은 출력하지 않는다. ConfigMap CA가 바뀌어 sidecar가 새 원문을 복사하더라도 catalog의 owner-pinned hash가 아직
갱신되지 않았으면 route transport는 실패로 닫히며, updater의 current UID/RV 대조 없이 자동 승인하지 않는다.

`render_release_pilot_route_rbac.py`는 한 실행 namespace에만 LWS get/create/delete, Pod·StatefulSet get/list,
NetworkPolicy list와 `workload` ServiceAccount get을 허용한다. cluster scope는 고정 namespace/node/Queue/webhook get뿐이고,
DNS Service와 controller Deployment는 각각의 namespace Role로 분리했다. Secret, Pod create/delete/exec, namespace/RBAC
쓰기, node list, Queue 쓰기와 다른 namespace LWS 권한은 없다. 전체 manifest와 회수 뒤 재부여할 binding-only manifest를
owner-private `/tmp`에 새 파일로만 쓴다.

## 실제 pilot 결과

현재 cluster UID와 제품 namespace·route ServiceAccount·Kubernetes Service/EndpointSlice·DNS·LWS/Volcano controller·
webhook·두 Ready node UID를 다시 고정했다. 기존 default-deny 아래 최초 projected token SelfSubjectAccessReview는 API
연결 timeout으로 끝났다. DB/회계 쓰기와 LWS 생성은 없었다. current Service/EndpointSlice IP만 허용하는 NetworkPolicy를
server dry-run 뒤 만들자 API 연결은 됐지만 Rancher kubeconfig CA는 in-cluster Service 인증서를 검증하지 못했다. 이 실패도
권한이나 실행으로 승격하지 않았다.

namespace `kube-root-ca.crt`를 Secret과 workload projection에 반영하고 세 deployment를 rollout했다. 최종 API와 두
serving worker Pod는 모두 Ready, container restart0이다. API Pod의 CA SHA-256은 owner-pin과 일치했고 mode0644,
route token은 mode0600이었다. 실제 projected route token의 권한 부여 전 29개 SSAR는 모두 false였다.

restricted 임시 namespace `gpu-platform-route-probe-v0237`에서 10개 RBAC 객체를 server dry-run/create했다. 같은 token으로
정확한 LWS/읽기 16개는 true, 위험 경계 13개는 false였다. 5개 binding을 각 UID precondition으로 DELETE하자 29개가 모두
false가 됐고, binding-only manifest를 dry-run/create하자 16/13 경계가 다시 복원됐다. LWS·Pod·StatefulSet은 생성하지
않았다. 마지막에 새 binding UID, Role/ClusterRole UID와 namespace UID를 각각 precondition으로 삭제했고 namespace 및
`route-rbac` label 객체 부재와 최종 29/29 false를 확인했다.

## 실패와 경계

- Rancher owner kubeconfig의 impersonation `can-i`는 실제 ServiceAccount 증거로 사용하지 않았다. Pod projected token의
  SelfSubjectAccessReview만 권한 결과다.
- 현재 kubectl은 `delete --preconditions` 플래그가 없어 첫 회수 명령이 mutation 없이 실패했다. localhost-only
  authenticated proxy에 Kubernetes `DeleteOptions.preconditions.uid`를 보내 CAS 회수·정리를 수행했다.
- API Pod 컨테이너 이름을 `api`로 잘못 지정한 첫 exec는 BadRequest로 끝났으며 올바른 `product` 컨테이너에서 재실행했다.
- 이번에는 실제 LWS, 사용자 프로그램, usage/release, 원장, Credit, allocation/fence 또는 GPU를 변경하지 않았다.
  NetworkPolicy와 route CA 전송 수정만 제품 namespace에 남고 임시 authority는 남지 않는다.

## 다음 필수 티켓

실제 제품 scope/Queue/workload ServiceAccount를 operator 경로로 준비하고 같은 renderer의 exact namespace 권한을 설치한다.
그 뒤 새 시험 OIDC token으로 제품 API/CLI의 draft→reserve→prepare→route→start를 실행해 CPU LWS 진행/ETA·중지와 기존 중앙
usage/release·원장·Credit 정산을 한 여정으로 대조한다. 응답 유실, worker 재시작, current UID/CAS와 cleanup도 포함한다.
그 전까지 route authority와 user LWS actual은 미수용이다. 지원 GPU P1-V2, 제한 kubeconfig, managed backup/RPO/RTO와
P3 수용은 그 다음 필수 범위다.

## 로컬 시험

renderer·transport updater·bundle 집중 시험은 **12/12** 통과했다. 전체265파일을 네 비중복 shard(101/65/44/55)로
실행해 1,956/1,005/1,051/1,163, 합계 **5,175/5,175**가 통과했다. 실패·오류·건너뜀0, shard별 기존 경고2이며 종료 뒤
pytest/PostgreSQL process와 `gputest-*` directory는0이다.
첫 전체 shard 실행은 제한 sandbox가 PostgreSQL·loopback TLS socket을 막아 완료 shard가474통과·11실패·setup error566으로
끝났고 나머지3개를 중단했다. fixture process/directory 잔존0을 확인한 뒤 동일 목록을 허용된 새 `/tmp` fixture 환경에서
재실행했으며 이 최초 결과는 제품 실패나 최종 통과 수에 합산하지 않는다.
Ruff/format801파일·제품 mypy435소스와 배포 script3개·compileall·원본11hash/268요구행/2,963링크 design check도
통과했다. 상세 결과는 [검증 기록](../evidence/release-pilot-route-authority-v0237-2026-09-28.json)을 따른다.
