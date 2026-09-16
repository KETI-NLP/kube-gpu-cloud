# ADR-003 — 실행 adapter·grant·반환 확인

날짜: 2026-09-16. 상태: 계약 채택, Kueue/Trainer runtime 선택은 PoC 조건부.

Kueue는 실행 admission, Trainer는 worker 수명, 플랫폼은 개인/팀/프로젝트 한도·시간·원장·의도를 맡는다. 로컬 Execution에 epoch/generation/grant/deadline을 지속하고 Kubernetes API와 DB 사이 분산 transaction을 가정하지 않는다. AdmissionCheck와 child admission 검증을 연결한다. unknown 실행은 살아 있을 수 있으므로 종료/fencing 전 재배치하지 않는다.

대안: 중앙이 직접 kubeconfig로 모든 실행을 관리하면 중앙 단절의 제한 집행과 credential 집중 문제가 생긴다. agent가 매 Pod에 배포될 필요는 없으며 cluster Deployment로 시작한다. node/device 반환 확인이 추가 권한/관측을 요구하면 인프라 adapter로 분리한다.

Lease expiry/Pod 삭제 ACK를 반환으로 쓰지 않는다. quota reservation→실제 allocation→cleanup evidence→ReleaseVerified→정산을 분리한다. 최대시간은 workload의 할당 구간 합집합, GPU-hour는 각 자원 합계다. checkpoint 완료는 영구 bytes/manifest 검증 뒤다.

영향: 일부 장애에서 가용 quota가 보수적으로 잠길 수 있지만 중복 실행을 막는다. 운영 수동 fencing/evidence가 필요하다. 실제 엔진이 child fencing·offline deadline·협조적 회수를 지원하지 못하면 adapter 보강 또는 Volcano/KAI 등 대안 PoC를 검토한다. 그 전에 지원 완료로 표시하지 않는다. engine 자동 선점이 최소 보호/checkpoint 유예를 우회하면 비활성화하고 별도 통제 경로를 검증한다.
