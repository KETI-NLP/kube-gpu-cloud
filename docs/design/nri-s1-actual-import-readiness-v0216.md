# v0.216 NRI S1 actual import 직전 current readiness

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-actual-import-readiness-v0216-2026-09-28.json),
[v0.215 no-hostPath smoke](nri-s1-no-hostpath-smoke-v0215.md)를 함께 본다.

## 목적과 현재 경계

새 Rancher Cluster Owner kubeconfig가 v0.215의 exact pilot target에 실제로 닿는지, actual secure import 전에 필요한
current identity·권한·helper·disk·artifact·객체 부재를 다시 읽었다. H200은 이 CPU import/smoke gate에 필요하지 않다.
이번 검사는 GET, SelfSubjectAccessReview와 기존 toolkit helper의 read-only `df`/`ctr images list`만 수행했다.

Secret manifest의 ephemeral bearer를 Kubernetes API에 보내는 server-side dry-run부터는 credential payload 전달이다.
일반적인 pilot 사용 승인과 구분한 명시 승인이 없어 실행 gate에서 요청 전에 중단했다. ConfigMap/Secret/NetworkPolicy/Pod
CREATE, transfer listener, node containerd import, smoke Pod, DELETE, host permission, GPU, DB·회계 변경은 모두 0이다.

## current actual 결과

- 새 kubeconfig의 context `local`, pinned Rancher endpoint와 CA SHA가 target과 일치했다.
- cluster, system/trial namespace, workstation1 UID와 boot ID를 두 round GET해 exact match했다.
- current subject는 `user-25cp2`이고 system namespace의 ConfigMap/Secret/NetworkPolicy/Pod create/delete 8개와 trial
  namespace의 Pod create/delete/get 및 pods/log get 4개, 합계 12/12 SSAR가 yes였다.
- import 네 exact 이름과 v0.215 smoke Pod 이름은 모두 부재했다.
- workstation1은 AMD64, Ready, schedulable, pressure 3종 false, containerd2.2.3-k3s1이다. GPU capacity/allocatable은
  1이지만 current 선언 request 합은 0이고 이 gate는 GPU를 요청하지 않는다.
- current toolkit helper UID `96d9acc1…40a1`는 expected digest `c927adbc…029c`, Ready, privileged이고 host `/`를
  container `/host`에 read-only mount한다.
- containerd filesystem available은 88,482,964KiB이고 exact candidate ref는 부재했다.
- private local archive는 78,337,830-byte gzip/SHA `b71795f1…20b`, 해제 tar196,661,760-byte/SHA
  `a1569da5…7b8`이며 local exact image ID `0eddcaa1…574d`, AMD64, user10001:10001, RepoDigest 없음이 유지됐다.

새 15분 IP-SAN self-signed CA, private key, 64-hex bearer와 새 plan을 owner-only `/tmp`에 만들고 renderer verifier를
통과했다. 이 plan은 승인 전 dry-run에도 쓰이지 않았으며 재사용하지 않는다. kubeconfig copy, materialized CA/token,
key/certificate/bearer, secret manifest, plan/receipt directory 전체를 삭제하고 parent 부재를 확인했다.

## credential 출력 사고와 후속 조치

node Pod 목록을 broad GET한 뒤 client-side로 줄이려던 한 read-only 진단에서 응답이 도구 출력 한도에서 먼저 잘려
filter가 실패했다. 그 결과 unrelated 완료 Rancher machine-cleanup Pod의 환경 변수 credential 값이 transcript에 한 번
나왔다. 값은 저장소·파일·증거에 기록하지 않았고 platform kubeconfig token이나 새 import bearer는 노출되지 않았다.
그러나 해당 Rancher machine/registration credential은 노출된 것으로 간주해 Rancher에서 회전해야 한다. 완료 Pod 삭제만은
credential 무효화 증거가 아니므로 회전을 대신하지 않는다. 후속 Pod 조회는 API 응답을 shell에서 최소 필드로 먼저 줄였다.

## 다음 승인과 실행 범위

다음 actual 단계에는 다음을 한 묶음으로 명시 승인해야 한다.

1. 새 ephemeral bearer가 든 Secret manifest를 pinned Kubernetes API에 server-side dry-run 및 CREATE로 전송
2. system namespace에 immutable ConfigMap1, Secret1, exact-egress NetworkPolicy1, importer Pod1 생성
3. 개발 host `10.1.92.1:18766`에서 최대420초 TLS로 exact78,337,830-byte archive 전송과 ACK 보존
4. workstation1의 exact ctr file/socket read-only mount를 사용한 containerd image-store import
5. node ref/content verifier, trial namespace CPU no-hostPath smoke, 두 journal의 known UID cleanup

runtime restart, 기존 image 삭제/GC, NRI socket chmod/lease, GPU workload, DB·회계는 이 승인 범위가 아니다. 승인 뒤에는
자격·certificate·plan·attempt를 모두 새로 만들며 v0.216의 만료·삭제된 plan hash를 재사용하지 않는다.

이번 증분은 제품 Python/SQL 변경이 없는 actual readiness 재검증이다. pytest는 새로 실행하지 않았고 v0.215의 집중32/32,
관련673/673, 전체5,032건 수집 수를 재사용하거나 새 통과로 세지 않는다. JSON parse, design/link check와 diff check만 통과했다.
