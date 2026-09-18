# Volcano/LWS 테스트 설치 검토 — v0.37

2026-09-18. 대상은 사용자 지정 test_cluster.yaml/local, kube-system UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, Kubernetes `v1.35.5+rke2r2`다. 개발 호스트와 별개다. **사용자가 이 범위의 설치와 CPU 시험을 명시 승인했고 설치·CPU 수용을 완료했다.** 세부 이력은 [검증 JSON](../evidence/volcano-lws-2026-09-18.json)을 따른다.

## 검토 대상

[고정 버전/원본 hash](../../deploy/serving-stack-lock.json), [manifest 준비기](../../scripts/prepare_serving_stack.py), [신규 설치기](../../scripts/install_serving_stack.py), [CPU 수용 시험](../../scripts/validate_lws_live.py).

검토 가능한 전체 생성물은 `.local/serving-v037/stack.json`이다. 원본 YAML 두 개의 SHA-256을 검증한 뒤 기존 자원의 변경 없이 새 자원을 생성한다. 원본 다운로드·변환 기록은 `.local/serving-v037/upstream`에 있다. YAML 해석은 개발 호스트 `/usr/bin/python3`의 PyYAML6.0.1을 사용하며 제품 runtime 의존성을 추가하지 않았다.

| 항목 | 수량·영향 |
|---|---|
| Namespace | 3: volcano-system, volcano-monitoring, lws-system |
| CRD | 14: Volcano11, LWS/DisaggregatedSet3. 클러스터 전체 API가 추가됨 |
| ClusterRole/Binding | 각각6. controller가 클러스터 객체를 조회·관리할 권한 추가 |
| Role/Binding | 각각2 |
| ServiceAccount | 5 |
| Deployment | 4: Volcano scheduler/controller/admission, LWS controller |
| Job | 1: Volcano admission 인증서 초기화, activeDeadlineSeconds300 |
| admission webhook 구성 | mutating3, validating6 |
| Service/ConfigMap/Secret | 5/5/1; controller가 인증서 Secret·leader lease 등 자식 자원을 생성할 수 있음 |
| 합계 | manifest63개. controller 생성 자식·기본 Queue·인증서는 추가되며63개가 전체 실행 객체 수는 아님 |

Deployment4개는 설치 후 후속 개발을 위해 유지한다. CPU 요청 합계1.3core·메모리1.75GiB, 각 container 상한1core/1GiB다. 초기화 Job은 별도100m/256Mi 요청·1core/1Gi 상한이다. controller 배치는 workstation1/amd64로 고정하고 system-cluster-critical 우선순위를 제거한다. Volcano scheduler API QPS50/burst100, 기존 manifest의2000에서 낮춘다. 신규 scheduler는 명시 `schedulerName: volcano`인 Pod를 대상으로 한다. 기존 default-scheduler/GPU Operator/CNI/CSI를 교체하지 않는다. preempt/reclaim action은 활성화하지 않으며 overcommit plugin을 제거한다.

namespaced webhook은 `gpu-platform.dev/serving-test=true` label을 가진 namespace에 한정한다. LWS Pod hook의 기존 objectSelector도 유지한다. **Queue/HyperNode 같은 cluster-scoped 객체에는 namespaceSelector가 적용되지 않는다.** 해당 신규 CRD들의 webhook은 클러스터 범위로 동작한다. 따라서 namespace 한정 설정만으로 설치 영향 전체가 격리됐다고 주장하지 않는다.

## 사전 검증과 변경 중단 조건

- 현재 Volcano/LWS/Kueue/Ray/serving 관련 CRD·controller를 조회했으며 없었다. 전체63개 이름도 각각404를 확인했다.
- namespace를 포함한 cluster 범위38개는 API 서버 `dryRun=All`에서201을 받았다. namespace 의존25개는 해당 namespace가 없어 제출하지 않았다. 이 결과는 controller 기동·실제 webhook·스케줄링 통과 증거가 아니다.
- 설치기는 생성 전 전체 이름 충돌을 검사한다. 기존 객체를 apply/patch로 덮어쓰지 않는다. cluster UID 불일치·기존 이름·조회 실패면 중단한다.
- 각 생성 전에 uncertain_create를 기록하고, 응답받은 UID를 기록한다. 응답 유실 후 기존 이름을 자동으로 소유권 승계하지 않는다. 명시 resume도 기존 기록의 UID·manifest hash가 일치해야 한다.
- controller readiness600초 초과 시 실패 기록을 남긴다. 실패를 성공으로 표시하거나 기존 인프라를 자동 변경하지 않는다.

## 설치 후 CPU 수용 시험

GPU 요청0, 기존에 캐시된 아키텍처별 PyTorch 이미지의 Python만 사용한다. 새 시험 namespace·전용 Volcano Queue와 ResourceQuota/NetworkPolicy를 생성한다. 필요한 Pod2개 합계500m/512Mi보다 Queue CPU 상한을250m로 작게 두어 부분 시작이 없는지 확인한다. 상한을1CPU로 올려 서로 다른 두 노드에서 그룹 readiness를 확인한다. worker 삭제 후 전체 그룹의 새 UID를 확인한다. 시험 namespace와 Queue는 UID precondition으로 삭제하고404를 확인한다. controller 설치는 유지한다.

이 CPU 시험은 모델 추론·GPU·Credit 통합의 증거가 아니다. local harness의 timeout/finally 정리는 독립적인 운영 deadline 보장이 아니며, harness/개발 호스트 장애 시 기록의 namespace·Queue를 조회하고 수동 정리해야 한다.

## GPU 시험 준비와 저장소

vLLM `0.29.0-cu129`의 amd64/arm64 image digest, Qwen2.5-0.5B-Instruct revision을 고정했다. 각 이미지 압축 크기는 약10GiB다. workstation1 실측 여유38,856,769,536bytes(약36.19GiB), spark 약3.33TiB다. 압축 해제 후 실제 추가 공간은 아직 측정하지 않았다. 보수적인 준비 기준 `3×압축 크기+10GiB`를 적용하면 workstation1은 약39.42GiB가 필요하여 이 기준을 통과하지 못한다. 이 값은 실측 이미지 확장량이 아닌 준비 기준이다. 기존 이미지/모델 캐시 삭제나 드라이버 변경은 하지 않았다.

GPU 시험은 저장소 준비와 선택 엔진의 실제 두 아키텍처 검증 후 별도 수행한다. 현재 생성된 inference manifest 자체를 실행 승인이나 예약으로 사용하지 않는다.

## 철거와 승인 상태

철거 전 해당 scheduler를 사용하는 Pod, LWS/Volcano custom workloads와 Queue를 조사하고 먼저 종료·반환을 확인한다. 설치 기록의 UID를 대조해 webhook→controller→RBAC/Service/ConfigMap→namespace 순서로 제거하고, CRD는 custom 객체가 없어졌음을 확인한 뒤 마지막에 제거한다. **CRD 삭제는 해당 custom 객체를 함께 지울 수 있으므로 기존 설치에 대한 일반 uninstall 명령을 제공하거나 실행하지 않는다.** 자동 생성 자식과 기본 Queue도 별도 확인한다. 현재 설치는 후속 개발을 위해 유지하며 철거를 실행하지 않았다.

자동 승인 검토가 공유 클러스터의63개 지속 자원 설치를 거절했다. 이유는 CRD·RBAC·controller·webhook 추가의 영향 범위에 대한 사전 검증 또는 명시 확인 필요였다. 이후38개 서버 dry-run과 나머지 namespace 의존 관계를 기록했다. 이후 사용자가 “이 범위의 설치와 CPU 시험을 허용한다”고 명시 승인하여 설치했다. 원본 LWS의 replicas2는 검토된 자원 범위와 달라 UID/resourceVersion precondition으로1로 줄였고 준비기에도 replicas1을 명시했다. 최종4 Deployment 각각1 Available,9 webhook selector/CA를 확인했다. 실제 CPU gang/그룹 복구와 두 시험 namespace·Queue 정리가 완료됐다. controller 설치는 승인대로 유지하며 GPU pull은 여전히 보류다.

공식 기준: [Volcano v1.15.2](https://github.com/volcano-sh/volcano/releases/tag/v1.15.2), [LWS v0.10.0 gang 연동](https://github.com/kubernetes-sigs/lws/blob/v0.10.0/docs/examples/sample/gang-scheduling/README.md), [LWS 설치](https://lws.sigs.k8s.io/docs/installation/).
