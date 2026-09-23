# v0.185 P1-O3 authority relay 수용 실행기

2026-09-23 KST. [현재 상태](status.md),
[검증 기록](../evidence/serving-o3-authority-relay-acceptance-2026-09-23.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 범위

`gpu-platform-authority-acceptance`는 새 queue나 회계기를 만들지 않는다. v0.182/v0.183의
`AllocationOutbox`·`ReleaseOutbox`와 v0.184의 pinned private transport를 그대로 열어, 두 node의
allocation source 2개와 node별 launch-fence/deadline/physical-release source 6개가 같은
cluster·authority binding·node/boot/device scope인지 먼저 검사한다. source ID, epoch, principal,
directory, registration file, token custody는 모두 서로 달라야 한다.

각 source에는 보존 raw가 적어도 하나 있어야 한다. 실행기는 central lookup-before-retry flush 뒤
outbox를 닫고 signing key 없이 다시 열어 두 번째 flush가 delivery 0인지 검사한다. 이어 각 local
session의 retained/ACK/head를 현재 central session의 source currentness·head와 다시 대조한다.
성공 결과는 owner-private 기존 directory descriptor 아래 O_EXCL/fsync receipt로 한 번만 기록한다.
receipt에는 credential, source path, raw envelope가 들어가지 않는다. 재시작 뒤에는 기록한 SHA-256과
strict shape/source/session 불변 조건으로 receipt를 다시 연다.

## 실패와 권한 경계

- 응답 유실 뒤 receipt lookup으로 복구하며 같은 raw를 무조건 재전송하지 않는다.
- 철회·회전, central head rollback/divergence, Gap/quarantine, raw/ACK 누락은 receipt를 만들지 않는다.
- exact 2 allocation + 6 release source 집합, 노드별 동일 scope/device, 서로 다른 custody가 아니면
  network contact 전에 거절한다.
- 기존 receipt 이름에는 덮어쓰지 않으며 동시 writer는 한 명만 성공한다.
- receipt의 `accounting_eligible`, `release_verified`, `settlement_authorized`,
  `physical_gpu_release_claimed`, `p1_o3_live_accepted`는 모두 false다. transport 수용은 user LWS 실행,
  release candidate 승인, 원장·Credit 변경이나 GPU 물리 반환 증거가 아니다.

## 현재 live preflight와 남은 gate

현재 H200 API는 read-only 확인 가능하지만 대상은 격리 pilot이 아니다. kubeconfig mode는 0664이고,
현재 namespace에는 기존 Kubeflow workload가 있으며 현재 service account는 그 namespace의 Job/Pod
CREATE만 가능하다. Node GET, 새 namespace, DaemonSet, ServiceAccount, Role, RoleBinding CREATE 권한은
없다. 따라서 node/boot를 고정하거나 host observer와 독립 authority source를 설치할 수 없다.
이번 live 확인에서 Kubernetes write, host 변경, managed DB 접속, source 등록, GPU 실행은 모두 0이다.

다음 gate는 전용 namespace·node/boot 조회·좁은 SA/RBAC·host rollback·schema061 managed DB/API/CA와
owner-private source credential이 실제로 제공된 격리 target에서 이 실행기를 real source raw로
통과하는 것이다. 그 receipt만으로 P1-O3를 완료하지 않고, 같은 실행 ID의 exact user LWS usage
candidate→challenge/attest/decide→기존 원장/Credit 및 장애/정리 실측까지 이어서 수용한다.
