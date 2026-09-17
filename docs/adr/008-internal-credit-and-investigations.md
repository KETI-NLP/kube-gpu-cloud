# ADR-008 내부 Credit 예산과 미확정 증거 조사

2026-09-17. 상태: 사용자 요청에 따른 설계 채택. Credit 구현은 후속이고 조사 기반은 v0.9 첫 구현이다.

사용자는 자원 사용량에 Credit 개념을 적용해 사용자별로 차등 제한하는 설계 추가와 후속 개발을 요청했고, 실제 결제 없이 내부 사용 예산으로 사용할 것을 확정했다. [Credit 설계](../design/credit-budget.md)의 μC 정수/유리수 가격, 불변 rate version, 한 payer wallet·계층별 roll-up 한도, quota와 원자 hold, 종료 증거 뒤 잔여 반환을 채택한다. 실제 가격/기간별 배정량은 확정하지 않는다.

Credit을 동시 quota로 대체하거나 GPU 개수만으로 모든 하드웨어를 같은 가격으로 취급하지 않는다. 원시 사용량과 가격 원장을 분리해 가격 변경이 과거 물리 사용량을 바꾸지 않게 한다. 장기 hold로 가용 예산이 묶이는 비용을 받아들이고, 짧은 incremental grant는 독립 deadline 검증 후 도입한다. 물리 반환 미확인 시 Credit도 자동 반환하지 않는다.

v0.8 CPU 취소 실패에서는 Pod 삭제로 종료 시각을 잃었다. 이에 [조사 계약](../design/observation-investigation.md)에 따라 잘못된 관측을 attempt 단위로 격리하고, append-only 조사 이력을 추가한다. 관리자의 자료 등록은 runtime 종료 증거를 대체하지 않는다. 자원 해제 attestations, 사용량 정정, Credit 상쇄/환급은 서로 다른 승인·회계 동작으로 후속 구현한다.

UR-02와 CR-01~05를 추가하되 원본 handoff의 요구/우선순위를 삭제하거나 재번호하지 않는다. 사용자 요청에 따라 FR-16/X-02의 Credit 경로를 후속 핵심 구현으로 앞당긴다. 결제 연동·운영 hard expenditure ceiling·운영 다중 승인 기능은 현재 제공한다고 표시하지 않는다.
