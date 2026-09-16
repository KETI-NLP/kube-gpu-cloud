# ADR-005 — 사용자별 kubeconfig와 테스트 클러스터 반영

날짜: 2026-09-16. 상태: 사용자 후속 요청을 설계에 반영; 구현·발급·설치 미수행.

사용자가 test_cluster.yaml을 제공해 테스트 대상 클러스터를 지정했고 사용자 접근 제한·kubeconfig 발급 기능을 제안했다. 기본 인계 FR 92개는 변경하지 않고 UR-01을 추가 추적한다. kubeconfig가 권한 정책을 담는 강제 수단은 아니므로 AccessLease+서버 인가+단기 인증+만료/회수 계약을 둔다.

기본 선택은 플랫폼 접근 gateway의 제한된 조회 경로와 CLI exec 인증이다. 직접 Kubernetes 접근은 project namespace 전체 조회 등 native RBAC로 표현 가능한 범위와 기존 OIDC/Rancher 연동을 검증한 경우만 후속 제공한다. 대안인 정적 관리자 token 복사·namespace만 바꾼 kubeconfig·사용자 직접 Pod 생성은 개인 quota/시간/객체 격리·회수 의미를 만족하지 않아 배제한다. gateway의 추가 운영 비용과 watch/로그 protocol 지원 비용은 R-07로 명시한다. 모든 Kubernetes API의 투명 프록시를 요구하지 않는다.

지정 테스트 환경은 RKE2 v1.35.5+rke2r2, GB10 arm64 Ready·TITAN RTX amd64 Unknown·GPU 미광고 cordoned amd64 노드의 혼합이다. 이전 기본 context의 1.33/Service quota 제약은 이 테스트 클러스터의 제약이 아니다. 테스트 cluster에서는 Kueue/Trainer/JobSet CRD가 목록에 없었다. 기존 GPU Operator·Canal·Longhorn을 자동 재설치하지 않는다.

영향: 컨테이너/라이브러리의 arm64+amd64 조합을 검증하고, 실제 2노드 GPU PoC는 TITAN 노드 복구 또는 다른 Ready GPU 노드 확보 후 진행한다. GPU 종류·driver/CUDA label 차이를 이유로 호환/불호환을 미리 단정하지 않는다. 혼합 노드에서 표준 분산 런타임이 성립하지 않으면 동일 계열 시험 노드 추가를 대안으로 둔다. namespace/GPU-hour/시간·설치 변경 범위는 여전히 미지정이다. 파일 제공은 이번 읽기 전용 조사 범위를 GPU 실행으로 넓히지 않는다.

후속 상태: workstation1 Ready/GPU=1 복구 및 사용자 개발 대상 확정은 ADR-006과 environment 최신 snapshot을 따른다. 이 ADR의 Unknown 관측은 작성 당시 이력이다.
