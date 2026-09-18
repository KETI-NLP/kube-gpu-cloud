# Volcano 학습 추가 RBAC 검토 — v0.50

v0.52 후속: [전용 bootstrap15개 검토](volcano-agent-live-review.md) 및 [실제 권한/GPU 수용](volcano-agent-live-validation.md)을 추가했다. 실제 token으로27SSAR/4HTTP를 통과했다. 권한 전용·성공 GPU scope는 모두 삭제/token401, 첫 미배치 실패 scope는 증거와 권한을 보존한다. 아래 v0.50/51 기록은 당시 적용 상태다.

v0.51 후속: [임시 CPU scope](volcano-training-cpu-validation.md)의 실제 namespace/Queue UID를 사용해 위 생성물4개의 이름404·서버 dry-run을 통과했다. 적용0·agent SA 생성0이므로 실제 agent 권한 수용은 아니다. 기존 운영 DDP namespace는404이며 bootstrap부터 재검토해야 한다. 아래는 v0.50 당시 이력이다.

2026-09-18. [실험용 학습 제어](volcano-training-control-contract.md)의 추가 권한 생성 계약이다. **이번에는 생성기/로컬 시험만 완료했으며 클러스터 적용·server-side dry-run은 하지 않았다.** 기존 Volcano1.15.2/LWS0.10.0 controller 설치를 반복하지 않는다.

기존 DDP 전용 namespace·agent-execution ServiceAccount·workload ServiceAccount, restricted Pod 정책, GPU2/CPU4/RAM8Gi와 Job2/Pod2/Service1 상한, 두 노드/namespace identity read 권한이 전제다. 다른 프로젝트와 namespace를 공유하지 않는다. 실제 적용 전에 이 선행 자원들의 현재 UID/권한과 Queue UID/Open을 읽어 대조해야 한다.

| 생성물 | 범위/권한 | 이유 |
|---|---|---|
| Role volcano-training | 지정 namespace, scheduling.volcano.sh/podgroups get/list/create/delete | 고정 그룹 생성·UID 복구·inventory·종료 후 정리 |
| 같은 Role | 지정 namespace, services list | 기존 rendezvous namespace inventory |
| RoleBinding volcano-training | 해당 namespace agent-execution 한 SA | 사용자/workload SA에 위임하지 않음 |
| ClusterRole gpu-platform-volcano-NAMESPACE | queues get, resourceNames=[설정 Queue 이름] | cluster-scoped Queue 신원/Open 확인 |
| 같은 이름 ClusterRoleBinding | 해당 namespace agent-execution 한 SA | 다른 Queue read나 Queue 변경 권한 없음 |

Role 1개에 두 rule을 포함하므로 실제 객체 수는 **4개**다. 새 CRD/controller/webhook/host socket/privileged Pod는 없다. secret/token/log 권한 추가가 없고 PodGroup patch/update도 허용하지 않는다. Kubernetes RBAC create는 resourceNames로 특정 생성 이름만 제한할 수 없으므로 PodGroup create/delete는 해당 전용 namespace 범위다. 제품은 compiler/attempt identity·UID precondition으로 제한한다. 운영 admission으로 그 경계를 강제하는 추가 방어는 아직 없다.

`python -m gpu_platform_agent.volcano_rbac --config PATH`는 설정 JSON을 읽고 RBAC JSON만 출력한다. API/credential 파일 내용을 읽거나 클러스터에 접속하지 않는다. namespace/Queue 값만 출력하며 CA·token 경로·GPU 이미지나 개인키를 출력하지 않는다. 실제 cluster UID/namespace UID/Queue UID가 확인되기 전에는 예시 UID로 설치물을 승인된 것으로 표시하지 않는다.

적용 전 절차: 전용 config 확인→현재 SA/namespace/Queue UID 조회→생성 JSON 보관/hash→현재 RBAC diff 및 server-side dry-run→승인 범위 대조→GPU0 시험 계획과 정리 기준 기록. 기존 사용자의 controller 설치·CPU 시험 승인은 유지되지만 임의 새 namespace/권한 범위를 승인으로 확장하지 않는다. 구체 적용이 필요할 때 이 결과를 먼저 완성한다.

rollback은 신규 등록 agent의 신규 전달을 먼저 비활성화하고, 실행 중인 작업의 Stop/terminal 근거·정리를 마친 뒤 이번에 생성한 RBAC UID만 대조해 삭제한다. 삭제 시 Queue/controller나 기존 DDP Role을 제거하지 않는다. Unknown rank 또는 유실된 생성 결과가 남으면 강제 예약 반환을 하지 않고 관측/중지 권한을 보존한다. 이번에는 설치한 자원이 없으므로 실제 rollback을 실행하지 않았다.

권한 근거: [Kubernetes RBAC 공식 문서](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)의 namespace Role·resourceNames 및 create 제한을 따른다.
