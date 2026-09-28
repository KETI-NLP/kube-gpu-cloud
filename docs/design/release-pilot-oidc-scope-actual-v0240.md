# v0.240 OIDC 회전과 실제 owner scope 수명

2026-09-29 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-pilot-oidc-scope-actual-v0240-2026-09-29.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 구현

`rotate_release_pilot_oidc.py`는 제공자 독립 pilot issuer의 공개 JWKS와 1시간 operator/user access token을 새 0700/0600
owner-private directory에 만든다. 서명 private key는 memory 밖으로 내보내지 않는다. prepare는 owner subject, cluster·namespace,
Secret·Deployment·ReplicaSet·현재 Pod controller UID와 spec hash를 고정한다. execute는 Secret UID/resourceVersion CAS로
`jwks.json`만 바꾸고 TLS certificate/key byte hash를 보존한 뒤, 기존 Pod UID precondition DELETE와 같은 ReplicaSet 소유의
Ready/restart0 대체 Pod를 요구한다. dry-run, Secret replace 또는 Pod delete 응답 유실 뒤 관측 기반 재시작, private JWK 부재,
descriptor/receipt digest를 시험한다. 실제 회전 뒤 추가한 ReplicaSet controller-chain pin은 로컬 하드닝이며 이번 actual 회전을
다시 수행한 증거는 아니다.

실제 Kubernetes가 ResourceQuota CPU `4000m`을 `4`로 canonicalize하고 NetworkPolicy의 명시적 빈 ingress/egress를 응답에서
생략한 것을 scope projection이 외부 drift로 잘못 판단했다. ResourceQuota/LimitRange의 정해진 quantity 위치만 Decimal 단위
의미로 비교하고, `policyTypes`가 고정된 NetworkPolicy의 정확한 빈 두 rule만 생략과 동등하게 처리한다. 다른 필드·배열 길이·
ownership/digest annotation은 계속 exact subset이다. scope planner의 전용 `gpu-platform-p-*` namespace를 user LWS binding도
허용하되 일반/default/kube namespace는 계속 거부한다. route RBAC renderer는 런타임이 검사하는 LWS1+Volcano3의 정확한
controller 4개와 LWS webhook2개를 모두 요구한다.

## 실제 pilot

owner subject `user-25cp2`, cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`에서 OIDC Secret UID와 TLS hash를 보존해
JWKS를 회전했다. 대체 issuer Pod UID는 `b47b9155-e30a-4485-82c1-639a29f619fd`이며 Ready/restart0이었다. 회전된 token으로
operator `2467ab57-7543-4a0c-b075-09202dfce50c`와 user `01b78469-0528-4540-8ffb-7749084f54a7`의 동일 tenant OIDC
`whoami`를 실제 TLS API에서 확인했다. private signing key와 token은 cluster에 저장하지 않았다.

CPU0 scope `abfacdb0-3035-40c2-a87a-a2dc376a3dd3`, plan SHA
`ac4d4329c82bc37c47e1f2b07eff14c884190be38c1209e194a4e814515601f1`를 제품 API CAS로 만들었다. 무권한 제품
scope worker가 첫 command를 9회 Unknown으로 끝냈지만 Kubernetes mutation은0이었다. worker를 exact Deployment UID CAS로
일시 중지하고 공개 reconcile을 만든 뒤 owner operator만 실행했다. actual API canonicalization 두 건을 위 수정과 공개
reconcile로 각각 복구했고, 최종 receipt `bddfddfd80a381fbf8eb91152828962afff4c11b3aa9c66564631868cff0417d`에서
11개 객체가 Ready가 됐다. 독립 exact-path GET의 UID와 DB observed UID, scope/owner/digest annotation은 모두 일치했다.

현재 dependency UID로 route RBAC 10개를 사전 부재→server dry-run→create했다. 최초 actual 렌더에 controller2개만 전달한
실수를 발견해 renderer를 controller4개 강제로 고쳤고, Volcano Role은 동일 UID/resourceVersion CAS로 admission/controllers/
scheduler GET만 갖게 했다. 새 user OIDC token으로 GPU0 두 노드 draft를 만들었으며 revision1·reservation false·GPU seconds0·
CPU upper bound30000을 확인했다. 그러나 namespace binding 수정이 포함된 새 제품 image가 아직 pilot에 반입되지 않았으므로
reserve/prepare/LWS를 실행하지 않고 draft를 공개 API revision2 `Stopped`로 끝냈다. workload policy revision2는 현재
`nvcr.io`, amd64/arm64 CPU digest 실행을 허용하도록 의도적으로 남겼다.

route RBAC은 current label/UID를 재확인해 10개 모두 UID precondition으로 회수했다. scope delete는 비동기 namespace 삭제로
첫 execute가 64-turn 상한에 도달했지만 POST/DELETE를 임의 재전송하거나 DB를 수정하지 않았다. 같은 descriptor 재시작 1회로
receipt `ca6ca56c737954a1bdc934d00dbcd1a4cba0caa0fff7a2a0708d15a3cc622b09`, revision72 `Absent`를 얻었다.
11개 원장 객체와 실제 namespace/Queue/ClusterRole/Binding, route RBAC은 최종 부재다. scope worker는 같은 Deployment UID,
replicas1/available1, 두 container Ready/restart0으로 복구됐다. Credit charged/held/provisional은 모두0이고 open interval0이다.

## 실패와 경계

- raw private writer가 bytes를 JSON writer에 넘긴 최초 로컬4건 실패와 actual PodList item의 TypeMeta 생략 실패는 수정 후 재시험했다.
- service PostgreSQL 포트포워드는 reset됐고 direct Pod 포트포워드도 한 DB client 뒤 종료돼 각 prepare/execute 직전 새 터널을
  사용했다. 실패한 prepare/execute는 cluster mutation0이거나 내구 command에서 관측 복구됐다.
- actual scope와 route 권한 수명은 수용했지만 user LWS actual, 진척/ETA, usage/release·원장·Credit 정산, GPU 실행·독립
  allocation/fence/물리 반환은 수용하지 않았다. 합성 fixture나 API404를 그 증거로 승격하지 않는다.
- 다음 필수 조건은 현재 source에서 v0.240 AMD64 제품 image를 offline build하고 승인된 TLS/ACK→workstation1 containerd
  import→독립 ref/content/GPU0 smoke 뒤 제품 Deployment4개를 동일 digest로 clean rollout하는 것이다. 그 뒤 새 scope에서
  placement/route/start→진척/ETA→stop/drain→기존 중앙 정산을 실제 수행한다.

## 시험

OIDC 회전, scope provisioning/operator와 route RBAC의 실패·재시작·canonicalization 집중 **41/41**을 통과했다.
전체268파일은 비중복 shard1,956/1,014/1,060/1,163, 합계 **5,193/5,193** 통과했고 실패·오류·건너뜀0, 각 경고2다.
Ruff/format807, 제품 mypy436+script3, compileall, design 11hash/268요구/2,984링크도 통과했다. 정확한 실행 구분과 잔존
검사는 [검증 기록](../evidence/release-pilot-oidc-scope-actual-v0240-2026-09-29.json)에 기록한다.
