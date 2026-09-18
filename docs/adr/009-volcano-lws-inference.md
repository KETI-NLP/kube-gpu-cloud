# ADR-009 — Volcano/LWS/vLLM 기반 멀티노드 추론 우선 통합

날짜: 2026-09-18. 상태: 사용자 방향 채택, 실제 설치·CPU 수용 완료, GPU 호환·serving admission 수용은 진행 중.

사용자는 기존 Volcano 등을 재사용하는 멀티노드 추론 통합을 다음 개발 단계로 선택했다. Python 플랫폼의 권한·quota·시간·Credit·원장·API/CLI는 유지하고 Volcano 배치, LWS 그룹 수명, vLLM 모델 추론을 adapter로 연결한다. 스케줄러/추론 엔진을 자체 재구현하지 않는다. Kueue/Trainer를 조건부 후보로 둔 ADR-003의 기존 학습 경로는 보존하며, 이번 serving 경로에 Kueue와 Volcano의 이중 admission을 구성하지 않는다.

첫 조합은 Volcano1.15.2/LWS0.10.0/vLLM0.29.0-cu129, 고정 공개 Qwen2.5-0.5B-Instruct revision, 한 모델의2노드 pipeline 병렬이다. Kthena·KServe·Ray는 필요성이 확인될 때 추가한다. 기존 두 노드 학습 성공을 새 추론 엔진 호환 증거로 재사용하지 않는다.

이번 구현은 인증된 계획 검증, immutable profile 기반 compiler, UID 소유 관계 관측기, 설치·CPU 수용 tooling이다. 계획은 실행/예약이 아니며 serving=false를 유지한다. 실제 설치의 shared cluster 영향은 자동 승인 검토 거절 이후 [검토서](../design/volcano-lws-install-review.md)에 구체화했고 사용자 명시 승인 후 설치·CPU 수용까지 완료했다. GPU pull은 workstation1 저장소 준비도 필요하다.

영향: [통합 계약](../design/volcano-lws-integration.md)의 R-04a→R-04b-CPU/GPU→R-04c를 우선 진행한다. 기존 로그 실측/mandatory ETA는 후속으로 유지한다. 기존 DB/migration/과거 미확정 회계는 변경하지 않는다. 실제 endpoint와 원자 Credit admission·복구가 연결되기 전에는 일반 serving 지원으로 표시하지 않는다.
