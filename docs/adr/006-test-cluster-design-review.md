# ADR-006 — 지정 테스트 클러스터와 설계 검토 후 구현

날짜: 2026-09-16 / 상세 설계 v0.2. 상태: **개발 대상·작업 순서는 사용자 확정**, 구체 배치/시험 값은 검토 제안.

사용자는 GPU 복구 확인 후 test_cluster.yaml의 클러스터를 향후 개발에 사용하고 상세 설계 문서를 검토한 다음 개발하자고 요청했다. 따라서 기본 KUBECONFIG의 다른 클러스터를 개발 대상으로 쓰지 않으며, 이번 작업은 문서 보완·자체 검토까지다. 기존 status의 즉시 구현 중심 재개 프롬프트보다 이 지시가 우선한다.

선택: source/DB/fake를 개발 호스트의 격리 환경에서 개발하고, 실제 Kubernetes/agent/학습/추론은 지정 테스트 cluster의 전용 namespace에서 검증한다. workstation2를 자동 uncordon하거나 기존 driver/CNI/CSI를 교체하지 않는다. 전용 관리 노드가 없는 상태에서 제어 서비스 HA를 주장하지 않는다.

GB10 arm64와 TITAN RTX amd64는 model pool과 검증 capability를 구분한다. mixed 2-node profile은 중복 물리 capacity를 추가하지 않는 view로 두며 상위 reservation을 공유한다. 동일 multi-arch image/runtime이 불가능하면 rank별 template 또는 동일 계열 시험 노드 대안을 검토한다. ‘두 Ready GPU’는 actual collective/학습/serving 지원 증거가 아니다.

대안: 모든 개발을 cluster에서만 하면 DB/domain 검증이 GPU/engine 설치에 종속된다. 반대로 fake만으로 끝내면 실제 멀티노드 요구를 만족하지 못한다. 두 계층을 단계별 검증하고 기존 P0 gate를 유지한다.

영향: 신규 test-cluster-development/transaction-contract/design-review 문서, T-12a/T-12b 분리, status/compatibility 최신화. Kueue/Trainer 세부 버전·runtime deadline/반환 증거는 실제 통합 전 gate로 남긴다. 사용자 검토 후 코드 구현 단계로 전환하고 범위 변경은 해당 ADR/추적표에 반영한다.
