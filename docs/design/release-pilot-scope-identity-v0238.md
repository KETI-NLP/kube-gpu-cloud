# v0.238 pilot scope provisioner identity isolation

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-pilot-scope-identity-v0238-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 구현 범위

pilot bundle에 automount가 꺼진 `gpu-platform-scope-provisioner` ServiceAccount를 추가했다. API와
user-serving worker는 기존 `gpu-platform-route`, 일반 worker는 `gpu-platform-runtime`, scope worker만 새 신원을 사용한다.
route token/CA materializer는 같은 검증된 전송 경로를 사용하지만 ServiceAccount 신원은 서로 공유하지 않는다.

renderer receipt는 scope 신원과 `scope_provisioner_rbac_installed=false`를 명시한다. route transport updater도 namespace,
Secret, route SA뿐 아니라 scope SA의 exact UID와 `automountServiceAccountToken=false`를 다시 확인해야 기존 Secret의 route
세 값만 CAS 갱신할 수 있다. 따라서 SA 교체나 자동 token mount drift를 숨긴 채 권한 입력을 갱신하지 않는다.

## 실제 pilot 결과

기존 제품 namespace에 새 SA를 server dry-run 뒤 생성하고 scope worker Deployment만 해당 SA로 교체했다. 최종 제품
Deployment 네 개는 모두 Available이고 Pod container restart는 0이다. API와 user-serving worker는 route SA, 일반 worker는
runtime SA를 계속 사용한다. scope SA UID는 `28c7dc08-bd99-4f53-abf2-c0583d7af89b`이고 automount는 false다.

새 scope worker의 실제 projected token으로 namespace·quota·limit·SA·NetworkPolicy·Role/Binding·Queue·ClusterRole/
Binding 생성과 exact get/bind/escalate를 포함한 34개 SelfSubjectAccessReview를 실행했다. Secret·Pod·LWS·list·foreign
delete/update/patch·impersonate 경계까지 **34/34가 false**였다. `scope-provision-authority` label의 ClusterRole/
ClusterRoleBinding과 probe namespace도 최종 0이다.

## 거절된 경로와 안전 경계

scope provisioning은 namespace와 cluster-scoped Queue/RBAC 생성이 필요하지만 Kubernetes `create`는 resourceName으로
제한할 수 없다. 제품 SA에 transient ClusterRole을 부여하려던 시도는 정책 검토 단계에서 자동 만료가 없는 cluster-wide
create 권한으로 거절됐고, server dry-run이나 create는 실행되지 않았다. 우회하거나 동일 권한을 다른 이름으로 만들지 않았다.

이번 변경은 scope authority를 설치하지 않으며 scope/user LWS/Pod를 만들지 않았다. DB usage/release, 원장, Credit,
allocation/fence, GPU와 보존 DB 변경도 0이다. ServiceAccount 분리와 무권한 상태는 실제 검증했지만 scope provisioning이나
사용자 전체 여정 수용은 아니다.

## 다음 필수 티켓

제품 Pod에 광범위한 cluster 권한을 상시 또는 임시 위임하지 않는다. 승인된 owner kubeconfig를 사용하는 로컬 one-shot
operator가 중앙 DB의 현재·불변 exact plan 한 건만 읽고 기존 `ServingScopeWorker`의 UID/spec-hash/create/reconcile/delete
수명주기를 실행하도록 한다. scope ID와 namespace/Queue/RBAC 이름을 plan에서 재계산하고 현재 권한·UID·CAS를 다시 확인하며,
Unknown POST는 재전송·입양·임의 정리하지 않는다. owner credential은 cluster Secret이나 제품 Pod에 넣지 않는다.

그 로컬 driver를 응답 유실·경쟁·재시작·replacement UID 시험으로 닫은 뒤 실제 CPU scope와 route RBAC, 제품 API/CLI의
LWS 생성→진척/ETA→중지→기존 중앙 usage/release·원장·Credit 정산을 수행한다. 지원 GPU P1-V2, 제한 kubeconfig,
managed backup/RPO/RTO와 P3 수용은 그 다음 필수 범위다.

## 로컬 시험

bundle/updater 집중 시험은 **9/9** 통과했다. 전체265파일을 네 비중복 shard(101/65/44/55)로 실행해
1,956/1,005/1,051/1,163, 합계 **5,175/5,175**가 통과했다. 실패·오류·건너뜀0, shard별 기존 경고2이며 종료 뒤
pytest/PostgreSQL process와 `gputest-*` directory는0이다. 첫 명령은 저장소 `PYTHONPATH`를 빠뜨려 실행 전 수집 오류56건으로
끝났고, 이 결과를 제품 실패나 통과 수에 합산하지 않았다. 같은 목록을 `PYTHONPATH=.`과 새 fixture로 다시 실행한 값만
최종 결과다. 정적 gate의 상세 값은
[검증 기록](../evidence/release-pilot-scope-identity-v0238-2026-09-28.json)을 따른다.
