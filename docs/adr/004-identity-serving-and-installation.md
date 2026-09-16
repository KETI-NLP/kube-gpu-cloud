# ADR-004 — 신원·선택 UI·추론·설치 소유권

날짜: 2026-09-16. 상태: 제품 경계 채택, IdP/serving engine/운영값 미정.

운영 인증은 OIDC, 신원별 object authorization을 API 하나에 모은다. CLI와 선택 웹에 정책을 복제하지 않는다. 1회 bootstrap도 CLI/API로 가능해야 한다. 개발 신원은 운영 profile에서 시작 실패한다. agent와 학습 보고 token은 다른 audience와 최소 scope를 쓴다. 대안 자체 계정/password 저장은 기존 IdP 미확인 상태에서 유지관리 범위를 늘리므로 우선하지 않는다.

기본 추론 FR-49/50과 선택 UI의 기본 기능 FR-34/55는 P0 출시 gate다. 설치 시 UI off는 기능 삭제가 아니다. 분산 추론 FR-87은 모델/수요 확인 전 후속 후보로 유지하되 그룹 수명 설계와 실제 2노드 PoC 계획을 작성한다. 사용자 답변이 초기 필수이면 M4 gate로 올리고 추가 용량·엔진 PoC를 포함한다. 기간 예산도 같은 방식으로 FR-16의 단계만 조정한다.

Compose는 개발, Helm은 운영 패키징 후보다. 플랫폼 chart는 API/worker/agent/선택 UI/자체 CRD/RBAC만 소유한다. driver/device plugin/CNI/CSI/Kubernetes/OIDC/storage와 Kueue/Trainer/JobSet 도입은 인프라 담당과 별도 버전 묶음/변경 계획을 통해 수행한다. 기존 cluster를 제품 chart가 자동으로 업그레이드하지 않는다. 현 context 접근만으로 설치를 진행할 수 없다.

기존 infra가 제품 CRD/admission 설치를 허용하지 않는 경우 중앙/fake 개발은 계속할 수 있다. 실제 shared GPU 통제는 관리자 연동 또는 별도 실행 클러스터가 필요하며 namespace 권한만으로 우회 방지/노드 fencing을 완성했다고 하지 않는다.
