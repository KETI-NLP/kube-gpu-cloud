# 기본·멀티노드 추론 상세 설계

v0.38에서 [배포 초안·quota/Credit 사전 점검](serving-drafts-contract.md)을 추가했다. 아래 v0.37의 지속 API 미구현 표기는 당시 상태다. 현재는 Draft/Stopped 저장과 preflight만 구현했으며 실제 Active 그룹·예약·정산·endpoint는 여전히 후속이다.
2026-09-18 / WP-14, v0.37 갱신. 기본 serving FR-49·50은 P0. 사용자가 실제 멀티노드 추론을 다음 우선 통합 대상으로 선택했다. 현재 구현·검증은 [Volcano/LWS 계약](volcano-lws-integration.md)을 따른다. 설치와 CPU gang/복구를 완료했으며 GPU 모델 추론·지속 서비스 수명은 아직 미완료다.

## API와 수명

ServingSpec: project_id, immutable model_version_id/image_digest, runtime_capability_id, resource_pool, replica_group_shape(nodes,gpu_per_node), min_groups, max_groups, placement(required,preferred), endpoint_auth_policy, startup/readiness/drain deadlines, owner_principal, service_class, SLO_profile_ref. max_groups=min_groups로 시작하면 autoscaling을 구현하지 않아도 기본 서비스 수명은 제공할 수 있다.

Deployment desired=Active/Stopped, revision은 단조 증가. ReplicaGroup 상태=Pending→Allocating→Loading→Warming→Ready→Draining→Stopped/Failed, health Unknown 별도. Endpoint routing=Unpublished/Active/Withdrawing. 전체 그룹의 필수 worker가 준비되고 모델 digest·내부 통신·health probe가 일치한 경우만 gateway에 등록한다. `Ready` Pod 하나를 전체 모델의 readiness로 간주하지 않는다.

운영 담당 변경은 과거 submitter/원장·모델 version을 바꾸지 않는다. endpoint는 인증/TLS·권한·모델 버전을 노출하고 비인증 health 공개 범위는 별도 제한한다. 플랫폼 API credential과 inference invocation credential은 audience/scope를 분리한다. gateway 경유를 NetworkPolicy로 강제하고 worker 포트를 외부에 직접 열지 않는다.

## 용량·실패·회계

최소 서비스 용량은 학습이 빌릴 수 없는 전용 quota/pool로 예약한다. 이를 물리 배치·현재 건강과 함께 검증하고 이미 돌고 있는 학습을 임의 종료해서 확보했다고 처리하지 않는다. GPU 사용률이 낮아도 serving은 idle 학습 회수 대상이 아니다. 최소 **Ready 그룹 수**가 기준이며 여러 worker 수를 replica 수로 합산하지 않는다. 용량 부족은 CapacityDegraded, 요청 제한/503과 사유로 노출한다. SLO 수치는 모델/부하 확정 뒤 지정한다.

장애 시 gateway에서 해당 group을 제외→새 요청 차단→진행 요청을 deadline 안에 drain→전체 worker 정리→반환 확인→동일 모델 revision으로 재준비한다. 이미 일부 streaming bytes를 보낸 요청은 다른 그룹의 출력과 이어 붙이지 않는다. 실행/외부 쓰기 여부가 불명확한 요청을 자동 재시도하지 않고 request ID·실제 모델·실패 이유를 반환한다. 엔진의 즉시 GPU 취소를 보장하지 않으며 지원 능력과 실제 해제를 관측한다. scale/rollout은 추가 용량 예약 후 readiness 검증하고 교체하며 최소 용량 침해는 명시 operation 실패로 표시한다.

각 group attempt의 allocation interval을 학습과 같은 원장에 기록한다. serving은 유한 작업 ETA가 없고 request health/latency/queue/throughput을 보고한다. 지속 서비스의 grant는 운영 정책 유효기간 내에서 갱신하며 중앙 단절 최대 유지기간과 만료 시 drain 정책을 별도로 정한다. hard budget과 최소 용량이 충돌하면 무한 연장하지 않고 사전 알림/신규 요청 차단/운영자 조치가 필요하다. SLO와 예산 동시 무조건 보장은 하지 않는다.

## backend 선택과 분산 모델

v0.37 첫 통합은 Volcano+LWS+vLLM과 고정 공개 Qwen2.5-0.5B-Instruct를 선택했다. 실제 엔진 검증 후 adapter가 LWS+Service/gateway를 관리한다. vLLM은 LLM 분산 serving 검토 후보일 뿐 모든 추론을 vLLM으로 고정하지 않는다. KServe 도입도 기존 운영·CRD 권한·필요 rollout 기능을 확인한 후 ADR로 결정한다. 학습의 Kueue queue에 지속 서비스를 그대로 넣지 않는다.

vLLM 공식 문서는 tensor/pipeline 병렬화와 multi-node 구성을 설명한다. 이는 플랫폼의 그룹 수명·인증·회계·복구를 자동 충족한다는 뜻이 아니다. 선택한 engine/model/GPU/network 조합과 제어 경로를 실제 시험해야 한다. [vLLM parallelism](https://docs.vllm.ai/en/latest/serving/parallelism_scaling/)

분산 추론이 초기 필수이면 FR-87/EX-37·AT-45를 M4 gate로 승격한다. 최소 PoC는 실제 서로 다른 GPU 노드 2대, 모델의 검증된 tensor/pipeline 조합, worker간 사설 통신, 충분한 VRAM/모델 저장소, 인증 gateway다. 단순 2개의 단일 노드 replica로 대체하지 않는다. 한 replica group의 worker 1개 지연·상실, partial readiness, 전체 취소, streaming 실패, 교체 중 최소 용량·학습 경쟁을 시험한다. 최소 용량 유지 중 교체까지 검증하려면 **2그룹 이상의 실제 자원** 또는 명시된 중단 시험창이 필요하며 2 GPU만으로 무중단을 약속하지 않는다.

Multi-LoRA/상주·퇴거/대체 모델/공유 cache는 M6 capability로 분리한다. 초기에는 미검증 cross-tenant cache 공유를 끄거나 모델/tenant별 엔진을 분리한다. 권한 없는 adapter를 기본 모델로 조용히 대체하지 않는다.

## 지정 테스트 클러스터의 용량 경계

현재 두 GPU 후보는 GB10과 TITAN RTX 각각 1개다. 기본 serving 1GPU의 최소 용량 보호와 단일 GPU 학습 경쟁을 먼저 검증하고, 두 GPU를 모두 요구하는 학습/분산 serving은 시험 창을 나눈다. 최소 용량을 지키면서 2GPU gang까지 동시에 실행하거나 분산 serving 2그룹을 무중단 교체했다고 이 장비 구성만으로 주장하지 않는다. 상세는 [테스트 배치](test-cluster-development.md)와 검토서의 G-SERVE를 따른다.
