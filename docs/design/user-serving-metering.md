# 사용자 LWS의 승인 자원량·UID 이력·내부 Credit 정산 — v0.93

2026-09-21, 기반 `485b3a6`. UW-LWS-4-account의 **중앙 연결** 단계다.
[기존 증거/정산 계약](serving-metering-contract.md)의 API·서명·원장·승인 트랜잭션을 재사용한다.
[첫 배포판 완료 기준](pilot-release-plan.md)의 P1 실제 관측 수용은 별도로 남는다.

## 문제와 변경

기존 usage 검사는 고정 시험 모델의 노드당 GPU1/CPU2000m/RAM8GiB만 허용했다.
사용자 LWS는 승인된 CPU/GPU/메모리가 다를 수 있으므로 유효한 보고도 거절됐다.
또한 v0.92 worker의 주기적 health journal과 기존 정산의 UidGraphObserved가 분리되어 있었다.

이제 immutable deployment plan에서 노드당 자원을 읽고, 사용자 그룹의 저장된 compiler 출력과
대조한다. leader/worker 각각 단일 container, 추가 init container 없음, requests=limits와 GPU
extended resource가 일치해야 한다. 일반 Kubernetes quantity parser를 새로 만들지 않고 우리
compiler의 정규 출력만 검사한다. 보고의 정수 자원량은 그 값과 정확히 일치해야 한다.
CPU-only의 GPU0도 계산하며 bool·임의 값·기존 시험 모델 수치로 대체한 보고는 거절한다.
이 검사는 노드의 실제 GPU 할당을 관측한 증거가 아니다.

주기적 health의 구조 검증된 graph를 기존 UidGraphObserved journal에도 기록한다.
현재 group/LWS/의향·event position 재검사와 같은 transaction이다. Pod 교체를 발견해 stop하는
관측도 보존한다. 따라서 재시작 뒤 기존 두 Pod만 보고해 전체 반환으로 승인하는 것을 막는다.
여러 세대의 Pod가 관측되면 기존 2-Pod 정산 계약으로 자동 정산하지 않고 Unknown을 유지한다.
과거 health 이력을 역산/backfill하거나 기존 Unknown을 해제하지 않는다.

## API·데이터·정책

- 기존 `/api/v1/serving-deployments/{id}`의 metering/source/usage/settlement API와
  `gpuctl serving`·Python client를 사용자 deployment ID에도 그대로 쓴다.
- GET `/metering`은 `resources_per_rank: {gpu, cpu, memory}`를 추가한다. 단위는 GPU개수,
  CPU millicore, memory byte다. argv/environment/credential을 반환하지 않는다.
- 기존 `serving-node-journal-v1`의 wire·schema1·서명 domain·context hash를 유지한다.
  context는 불변 binding과 manifest hash를 포함한다. 실제 관측자는 이 scope의 실측치를 보고한다.
- DB schema053과 SQL001..053은 그대로다. 새 원장이나 별도 청구 계산기를 만들지 않는다.
- 현재 관측자/서명/순서·previous hash·최초 rank/node/Pod/container/start 신원과 누적성,
  종료 시간 단축/재개 금지, admin/소유자/usage/release/reviewer 분리는 기존 규칙을 유지한다.
- 폐쇄 구간만 원장에 반영한다. 단가 snapshot·UTC 기간·정수 자원시간·반올림은 공통 Credit 경로다.
  보고 누락·API404·시간 경과·health 성공만으로 종료 시각이나 반환을 만들지 않는다.

정산은 `Submitted → Stopping → ApiAbsent → Settled`를 따른다. ApiAbsent에서도 hold는
Unknown이며, 전체 rank의 폐쇄 구간·최신 challenge·독립 반환 서명·별도 관리자 승인이 필요하다.
source 철회·보고 갱신·challenge 만료 뒤에는 이전 증거로 승인할 수 없다.
반환 증거 제출과 최종 승인 때도 최신 snapshot의 자원량을 승인 계획과 다시 대조한다. 과거 버전에서
작은 자원량을 잘못 수용한 이력이 있더라도 이를 그대로 반환 승인하지 않는다. 감사 실패는 구간/원장/
Credit/승인/상태를 함께 rollback한다. 재전송·동시 승인·서비스 재생성은 같은 DB journal을 사용한다.

## 검증과 실제 환경의 경계

[통합 테스트](../../tests/test_user_serving_metering.py)는 실제 새 PostgreSQL/API/사용자 runtime
경로 위에 **합성 Kubernetes·health·usage/release journal**을 사용한다. CPU-only와 GPU 사용자
자원량, 정수 자원시간, 중복·동시 승인, 재시작, 잘못된 자원·순서·scope, 누락 rank/fence/process,
철회/만료/새 보고, Pod 교체 이력과 감사 rollback을 검증한다. 기존 시험 모델 정산과 drain 회귀도
검증한다. 최종 집계와 로그 hash는 [검증 JSON](../evidence/user-serving-metering-2026-09-21.json)을 따른다.

합성 서명은 실제 node allocation/CRI/GPU/fence를 확인한 결과가 아니다. 이번에는 클러스터 접속,
GPU 작업, 관측기 설치, 호스트 변경을 수행하지 않는다. 이전 시험 DB를 시작/migrate하지 않으며
새 시험 fixture만 `/tmp`에서 생성·종료한다. 일반 serving gate를 열지 않는다.

## 요구 추적과 다음 티켓

| 요구/티켓 | 이번 완료 기준 | 남은 실제 수용 |
| --- | --- | --- |
| FR-07/14/15/16·UW-LWS-4-account-central | 승인 자원량과 공통 원장/Credit, 중복 차감0·부분 반환 금지 | 독립 raw allocation/전체 반환/fence→중앙 실측 대조 |
| FR-02/03/05/26·NFR-01/03 | 현재 source·독립 승인·원자 rollback·UID 교체 뒤 Unknown | 관측자 신원/키 배포·권한 및 장애 신뢰 경계 |
| FR-49/50/87·UR-02 | 사용자 LWS의 기존 API/Python/CLI 정산 사용 | 사용자 GPU 모델·rank 장애와 최종 정산 통합 |
| P1-observer / 다음 구현 | 기존 node/device observer·allocation lifecycle 중 재사용 경로 결정, user LWS scope 연결 | 실제 원시 자료 보존/검증 없이 synthetic true를 제출하지 않음 |
| P1-gpu / 다음 수용 | 제한된 사용자 GPU 모델의 양 rank 결과·기한·회수 | 노드 현재 건강/장치 점유를 확인하고 새 범위에서 시험 |

P1-observer와 P1-gpu 다음에는 [고정된 P2/P3](pilot-release-plan.md)로 넘어간다.
개발 항목 추가 자체를 진척으로 계산하지 않고, 각 완료 조건의 통과 여부를 기록한다.
