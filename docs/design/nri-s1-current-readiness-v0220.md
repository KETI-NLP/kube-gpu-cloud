# v0.220 NRI S1 current read-only readiness 재검증

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-current-readiness-v0220-2026-09-28.json),
[v0.219 전체 회귀](local-full-regression-v0219.md)를 함께 본다.

## 목적과 credential custody

사용자가 Rancher Cluster Owner로 다시 받은 kubeconfig가 v0.216의 exact pilot target에 현재도 닿는지, 실제
secure-import 직전 identity·권한·helper·disk·artifact·객체 부재를 mutation 없이 다시 확인했다. 첨부 원본은
mode0664였으므로 도구 입력에 직접 쓰지 않고 새 mode0700 `/tmp` directory의 single-link mode0600 사본으로만 사용했다.
context/endpoint/embedded CA hash와 token-only credential method를 비밀 원문 없이 확인했다.

probe와 materializer는 kubeconfig를 inherited descriptor로 읽고 cluster·두 namespace·node identity를 두 round
대조했다. materialized CA/token/receipt는 mode0700/0600에서 offline verify한 뒤 kubeconfig 사본·target과 함께 정확한
임시 parent를 삭제해 잔존0을 확인했다. token 원문/base64/hash는 stdout·문서·저장소에 남기지 않았다. Rancher token의
만료 시각은 kubeconfig만으로 검증할 수 없으므로 `credential_expiry_verified=false`다.

## current actual 결과

- context `local`, endpoint와 CA SHA가 pinned target과 일치했다. cluster, system/trial namespace, `workstation1` UID와
  boot ID의 두 round exact identity가 유지됐다.
- current subject는 `user-25cp2`; system namespace ConfigMap/Secret/NetworkPolicy/Pod create/delete 8개와 trial
  namespace Pod create/delete/get/log-get 4개, 합계 **12/12** SelfSubjectAccessReview가 yes였다.
- import ConfigMap·Secret·NetworkPolicy·Pod와 v0.215 smoke Pod, exact 5개 이름은 모두 부재했다. 이는 real cleanup,
  node image 제거, GPU 반환 또는 회계 해제 증거가 아니다.
- `workstation1`은 AMD64, Ready, schedulable, Memory/Disk/PID pressure false, containerd2.2.3-k3s1이다. NVIDIA GPU
  capacity/allocatable은 1/1이고 현재 105개 container spec의 선언 GPU request 합은 0이다.
- current toolkit helper UID `96d9acc1…40a1`, image digest `c927adbc…029c`, Ready·privileged와 read-only `/host`가
  유지됐다. exact helper의 read-only exec에서 containerd filesystem available은 88,476,688KiB이고 candidate ref는
  header-only로 부재했다.
- local archive는 mode0600 single-link, gzip 78,337,830-byte/SHA `b71795f1…20b`, 해제 tar
  196,661,760-byte/SHA `a1569da5…7b8`이다. Docker image ID `0eddcaa1…574d`, AMD64, user10001:10001,
  RepoDigest 없음도 socket 허용 read-only inspect에서 일치했다.

H200은 이 CPU import/smoke gate에 필요하지 않다. 현재 node가 광고하는 GPU 1개가 H200이라는 뜻도 아니며 GPU 모델,
driver/CUDA/NCCL·실행/반환은 별도 P1-V2 actual 수용에서 확인한다.

## 효과와 남은 gate

이번 실행은 exact GET, SelfSubjectReview/AccessReview, 기존 helper의 read-only `df`/`ctr images list`, local artifact/image
inspect뿐이다. Kubernetes object create/delete, Secret payload delivery, transfer listener, node image import/delete,
runtime restart, host permission, NRI socket, GPU workload, DB·중앙 회계 변경은 모두0이다. 제품 code/SQL/lock 변경과
pytest 재실행도0이며 최신 전체 회귀는 v0.219의5,069/5,069다.

v0.216 transcript에 노출된 unrelated Rancher machine/registration credential의 회전 완료는 이 kubeconfig나 read-only
probe로 증명되지 않았다. 해당 회전과 다음 exact 범위의 명시 승인이 남았다: fresh ephemeral Secret payload의 server
dry-run/CREATE, system namespace 4객체, 개발 host `10.1.92.1:18766` 최대420초 78,337,830-byte TLS transfer+ACK,
`workstation1` containerd import, node ref/content·trial CPU smoke, known UID cleanup. runtime restart, old image GC,
NRI socket lease, GPU, DB·회계는 이 범위 밖이다.
