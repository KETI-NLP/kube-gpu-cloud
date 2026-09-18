# Volcano 학습 rank Job CPU 수용 — v0.51

2026-09-19. 기반 a9e21f4. [v0.50 제어 계약](volcano-training-control-contract.md)의 후속 T-VOL-03 scheduler 수용이다. [기존 설치·CPU 시험 승인](volcano-lws-install-review.md)을 적용한다. 새 controller·CRD·RBAC 설치나 GPU 시험을 포함하지 않는다.

## 구체 시험 범위

[실행 도구](../../scripts/validate_training_volcano_live.py)는 개발 호스트에서 사용자 제공 kubeconfig를 메모리로 읽어 고정 cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`을 검사한다. 실제 노드 workstation1/amd64·spark-6bd6/arm64의 UID·Ready·압력·taint·캐시 이미지와 기존 controller4개의 설치 UID/Available을 대조한다. 현재 조회된 workstation2는 사용하지 않는다. 기존 DDP namespace `gpu-platform-dev-p-ddp`는 조회 시404였다. 운영 agent SA/권한을 존재한다고 간주하지 않는다.

새 임시 namespace `gpu-platform-dev-p-volcpu-<random>`와 Queue `gp-volcpu-<random>`, ResourceQuota·양방향 차단 NetworkPolicy를 생성한다. namespace restricted 정책, quota CPU1/RAM1Gi/GPU0/Pod2/Job2, rank당 CPU250m/RAM256Mi, digest 고정 이미지의 imagePullPolicy Never, 토큰 mount 금지·비root·read-only rootfs·capabilities drop·NVIDIA_VISIBLE_DEVICES void를 적용한다. 이 범위는 기존 승인된 임시 CPU namespace·Queue 시험보다 자원 상한이 작다. 기존 Queue/namespace/controller를 변경하지 않는다.

세 시나리오를 순서대로 실행한다. 각 시나리오에서 PodGroup1개와 rank Job2개, minMember2, minResources CPU500m/RAM512Mi를 사용한다. 각 Job activeDeadlineSeconds90, Python sleep15 또는60초, backoffLimit0이다. probe는 GPU 제품 compiler 결과를 변형하지 않는 별도 fixture이며 실제 분산 학습을 수행하지 않는다.

1. Queue CPU250m에서10초간 두 Pod 모두 미배치 확인 → 자기 Queue만 CPU1로 변경 → 두 고정 노드 Running → 양 Job Complete 확인.
2. 부족한 Queue에서 같은 대기 확인 → 두 Job UID 삭제 → Pod0 → PodGroup UID 삭제. Pending 취소의 물리 GPU 반환/중앙 Credit 수용으로 해석하지 않는다.
3. 부족한 Queue 대기 → 해제·두 노드 Running → rank1 Pod UID 삭제 → peer/대체 Pod 관측 → 두 Job·Pod·PodGroup 정리. Volcano 자체의 전체 rank 재시작이나 제품 agent 복구를 가정하지 않는다.

Queue 변경은 UID 및 resourceVersion 대조로 한다. 생성 전 manifest/불확실 intent를 기록하고 응답 UID를 보관한다. 응답 유실 root는 자동 소유권 승계/삭제하지 않는다. 시나리오 후 Job → Pod0 → PodGroup 순서로 정리한다. finally는 확인된 namespace를 UID 삭제하고404를 확인한 뒤 확인된 Queue를 UID 삭제한다. namespace 정리 실패면 Queue 삭제를 멈추며, 해당 result.json으로 조사한다. 실행 중 개발 호스트 장애 시 자동 finally는 보장되지 않는다. Job deadline은 Pending namespace/Queue의 독립 GC를 보장하지 않는다.

## 추가 RBAC의 검토 경계

[추가 RBAC 생성기](../../packages/agent/src/gpu_platform_agent/volcano_rbac.py)를 실제 시험 namespace/Queue UID에 맞춰 실행하고 Role·RoleBinding·ClusterRole·ClusterRoleBinding4개 각각 기존 이름404와 server dryRun=All을 검사한다. `rbac.json`과 hash·Absent→Proposed diff를 남긴다. SA는 생성하지 않고 TokenRequest도 하지 않으며 권한을 적용하지 않는다. 이 결과는 API의 RBAC manifest 수용이며 agent-execution SA의 실제 allow/deny 시험이 아니다. 임시 namespace/Queue 정리 후 그대로 설치할 수 있는 운영 설정도 아니다.

운영 학습 agent에는 새 전용 namespace/SA·기존 DDP bootstrap 권한과 위4개 추가 권한을 함께 구체화해야 한다. 현재 없는 운영 namespace에 dry-run 통과나 실제 권한 보유를 주장하지 않는다.

## 결과

2026-09-19 KST(시작2026-09-18T15:04:20Z), 세 시나리오를 모두 통과했다. [실측 JSON](../evidence/volcano-training-cpu-2026-09-19.json), 로컬 원본 `.local/serving-v051/live-1/result.json`을 따른다. 개발 호스트는 실측의 development_host, 실행 클러스터는 위 고정 UID로 분리한다. Kubernetes1.35.5+rke2r2·containerd2.2.3-k3s1, Volcano1.15.2·LWS0.10.0 controller4개 UID/Available을 확인했다.

정상 양 rank Complete, 각 시나리오10초 gang 대기, 두 노드 배치, Pending 취소 후 Pod0, rank1 손실 후 나머지 Job/Pod 정리를 통과했다. rank1 UID `73efea11-1748-4709-a7f0-ec57b212ee73` 삭제 뒤 rank0 UID `31fe4e75-7e30-4db6-9b1a-d71a07099f62`는 남아 있었다. 이는 순간 관측이며 장시간 재시작/복구 보장으로 확대하지 않는다. 전체 rank 중지·재시도·checkpoint 복구는 플랫폼 학습 controller/adapter의 책임이다. leader(rank0) 손실과 실제 제품 agent 장애는 별도 수용이다.

명시 생성13개(namespace1·quota1·NetworkPolicy1·Queue1·PodGroup3·Job6)와 controller 생성 Pod를 정리했다. 결과 파일의 cleanup12개는 개별 Job6·PodGroup3·주입 삭제 Pod1·root2의 삭제 기록이며 전체 객체 수를 뜻하지 않는다. namespace UID `2fc14645-af59-4522-8d11-4e44cc1c5a14`, Queue UID `2f1542db-9b4b-4b15-a812-0c3a7c5f53b6` 삭제 뒤 독립 후속 GET에서 둘 다404를 재확인했다. 기존 controller4개 UID/Available1과 default/root Queue가 유지됐다. 불확실 생성·정리 오류는 없었다.

추가 RBAC4개는 server dry-run 통과, 실제 설치0·발급 token0이다. 관련 자동 시험103개(compiler37·기존 제어56·새 harness10)와 ruff/format328파일·제품 mypy218소스·새 script 단독 타입 검사를 통과했다. 전체1,769개는 수집 수이며 이번에 전체 재실행하지 않았다. 제품 package/SQL/OpenAPI/lock 변경은 없다.

이번 범위는 scheduler CPU gate이며 GPU DDP·API/worker→실제 클러스터·Credit 회계·독립 반환/시간 집행 수용은 별도로 남는다. GPU 요청0·image pull0이며 GPU 사용료를 생성하지 않았다. 보존 DB18개·과거 Unknown workload에 접근하거나 상태를 변경하지 않았다. 학습용 기존 캐시만 사용하므로 vLLM 추론의 마지막 디스크 부족 판정을 해소한 것이 아니다.

## 다음 구현·검증 기준

- T-VOL-03b: 실제 전용 agent namespace/SA·기존 DDP 권한+추가4권한·named Queue의 재현 가능한 bootstrap/설정과 UID 정리. allow/deny matrix는 PodGroup CRUD·해당 Queue get 허용, 다른 Queue/namespace·Queue 변경·token 발급 거절. 새 권한 범위는 구체 manifest로 검토한 후 적용한다.
- T-VOL-03c: 등록된 agent/API/worker를 통한2GPU DDP 정상 결과·취소·rank0/rank1 손실·응답 유실/재시작. 사전 GPU 가용·시간/내부 Credit 한도를 고정하고 두 rank 수치·원장·reservation/hold를 대조한다. CPU probe를 이 수용의 대체로 계산하지 않는다.
- T-VOL-02 확장: Volcano scope의 checkpoint/report/restore 및 독립 group 복구. 전체 rank UID/반환 증거가 없으면 Unknown/예약 보존, 구세대 관측으로 신규 attempt를 반환하지 않는 시험이 필요하다.
