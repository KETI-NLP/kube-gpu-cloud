# 관측 보정 image의 실제 노드 반입 검증

2026-10-02 KST. 기준 `4a929ec`, 개발 증분 v0.256, 반입한 제품 image v0.254, DB schema062다.
[증거](../evidence/release-pilot-relay-image-v0256-2026-10-02.json)를 함께 읽는다. 기존 승인 범위에서
ACK와 archive witness 경쟁 보정을 포함한 image를 workstation1에 실제 반입하고 독립 ref/content 및
비특권 CPU smoke를 수용했다. 제품 Deployment rollout이나 실제 node-side 관측 ACK·archive·GPU 정산은 아니다.
첫 배포판은 미완료다. 제품 자격과 API 신뢰체계 복구 및 별도 storage/API 변경 승인은 계속 응답 대기다.

## 현재 대상과 승인 범위

05:51:06 UTC current subject `user-25cp2`, cluster/system·trial namespace/node UID와 boot, Ready·pressure·
cordon 및 임시 객체·기존 helper 접근 권한을 재검사했다. 기존 helper의 UID/image를 exec 전후 대조했고
containerd 저장 경로 `/host/var/lib/rancher/rke2/agent/containerd`의 가용82,555,396KiB를 확인했다.
처음 k3s 저장 경로 조회가 실패했을 때는 생성하지 않았고, rke2 경로를 확인한 뒤 전체 preflight를 다시 수행했다.
개발 host10.1.92.1:18766과 실행 노드10.1.92.11을 구분한다. 신규 observer·RBAC·NRI socket 변경·GPU 실행은0이다.

새 owner-private credential과 짧은 수명의 TLS certificate/bearer, 공식 private plan을 사용했다.
server dry-run4/4 뒤 ConfigMap·Secret·NetworkPolicy·import Pod4개만 기존 journal/head CAS로 생성했다.
매 신규 변이에서 current 대상·subject/access를 검사했다. 승인된 containerd image 반입에는 host socket 쓰기가 있다.
제품 Secret·DB·API CA/trust·PVC 변경을 이 승인에 포함하지 않았다. 실제 반입은 기존128MiB 제한을 유지했다.

## 실제 전송과 노드 검증

gzip120,623,728bytes의 SHA는 선행 [offline 후보](release-runtime-relay-image-v0255.md)와 exact다.
TLS download1과 내구 ACK를 확인했다. 서버 receipt의 `client_received_ack_response_verified=false`는 유지한다.
반입 Pod는05:57:23 UTC Succeeded/exit0/restart0이며 공식 완료 표식을 검증했다.
전송 ACK 전의 조기 검사는 `NodeImportTransferOrPlanInvalid`, Pod 종료 전의 조기 검사는
`NodeImportPodNotAccepted`로 거절됐다. 같은 서버/Pod를 관찰했으며 재반입하거나 POST를 반복하지 않았다.

기존 helper의 독립 read-only ref/content 검사는 다음을 수용했다.

- image `gpu-platform-pilot-runtime:local-v0254`
- config ID `sha256:6b07e49685215e691937a65a3f195b9bfe62e7d27880eaf9681b37f60c09ebcb`
- OCI index `sha256:964b478c0c1451f0e183484fae3c31e8c949563b9bb51eaf5c0884eef4e038bb`

이는 선행 local image의 ACK/witness 보정 소스를 포함한 artifact 반입 증거다. 이번 노드에서 실제 source outbox를
relay하거나 사용자 LWS를 실행한 것은 아니다. NRI 서명·ACK·CPU smoke를 allocation/fence 권한으로 승격하지 않는다.

## CPU smoke와 정리

같은 image의 공식 GPU0·hostPath0·비특권 smoke는05:58:34 UTC Succeeded/exit0/restart0이며 imageID와 표식이 exact다.
import4개와 smoke1개를 저장 UID·CAS head로 정리하고 각각 journal directory 안의 cleanup receipt를 기록했다.
처음 smoke receipt의 상위 directory 경로는 계약에 따라 거절됐고, 정리를 재실행하지 않고 올바른 경로로 기록했다.
Secret·ConfigMap·smoke의 pending 삭제는 같은 journal의 GET 부재 확인으로 완료했다. 이때 lifecycle의
`reconciled_after_response_loss`는 재개 경로 분류이며 실제 응답 유실을 주입했다는 뜻이 아니다.

최종18766 listener0이다. node image는 보존했고 보호 원문/key/outbox와 제품 자원은 변경하지 않았다.
임시 token·전송 bearer·server key 사본3개만 exact path/owner/mode 확인 후 삭제했다. 삭제 파일의 복구를 보장하거나
secure erasure를 주장하지 않는다. private forensic plan·journal/receipt와 원본 kubeconfig는 보존했다.
짧은 수명의 bearer가 포함된 private plan을 공개하거나 Git에 넣지 않는다. 기존 자격 노출 사고의 복구를 주장하지 않는다.

## 시험과 보존

제품·시험 소스 변경0, 신규 시험0이다. 기존 실패·응답 유실·경쟁·재시작 경계를 포함한 최종7파일 관련135/135,
36.99초·exit0·실패/오류/건너뜀0·경고2다. 첫 제한 sandbox 실행의124통과/11실패는 loopback socket의
EPERM이며 최종 통과와 합산하지 않는다. 전체5,647건은1.35초 수집만으로 전수 실행 성공이 아니다.
실제 dry-run4/4·반입·smoke 결과도 pytest 합계에 더하지 않는다. SQL001..062/uv.lock63파일과 동결45 SHA를 유지했다.
원본11문서 hash·요구268행·design3,100링크/fence와 인계9문서/567링크를 검증했다. 공개 증거의8개 artifact SHA와
실제 cleanup/import/smoke receipt 및 JUnit도 대조했다. 보존35DB를 시작하거나 migrate하지 않았고 이번 DB 접촉/정산0이다.

## 다음 필수 개발과 실제 시험

다음은 승인된 current 대상/route에서 기존 공식 운영자의 **제품 자격/API CA·전체 client trust와 custody 복구**,
옛 자격 거절·새 TLS와 DB5역할·제품 복귀 수용이다. 승인 응답 없이 제품 자격을 변경하거나 노출 자격을 사용하지 않는다.
복구 후 이번 node image의 정확한 manifest/CAS rollout·readiness·멱등 재개를 수용한다. 반입 준비를 반복하지 않는다.
별도 승인 후 영속 archive/PVC·원문16 witness·same-store 재시작, 실제 node-side ACK·사용자 실행 전체 source/currentness를
연결한다. P1-O3 독립 allocation/fence·동일 실행의 비영 중앙 usage/release·원장·Credit, 지원 GPU 다중 노드 학습/추론,
같은 설치의 공식 P2 사용자 여정, P3 배포/장애/복구와 고정 RC 전체 회귀가 남는다. 과거 Unknown은 소급 해제하지 않는다.
