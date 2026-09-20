# 사용자 CPU checkpoint·복원 수용 — v0.83

2026-09-21 KST. [시험 범위](storage-probe-2026-09-21-review.md),
[사용자 checkpoint 계약](user-checkpoints.md), [OIDC 인증](oidc-access-token-contract.md)을 참조한다.
ClusterIP 보완 후 CPU baseline/save/restore를 모두 수용했다. 원시 자료와 최종 검증은
[증거 JSON](../evidence/oidc-user-checkpoint-2026-09-21.json)을 따른다.

## 구현

사용자가 제출하는 Python 프로그램·실제 SDK 소스로 다음 세 경로를 연결했다.
서버가 모델이나 작업 종류를 고정하지 않는다. 여기의 작은 선형 모델은 수용 시험용이다.

1. baseline: 서로 다른 두 노드에서 CPU/Gloo DDP4step, 양 rank weight1.875.
2. save: DDP2step, weight1.5와 step·rank·learning rate를 사용자 JSON으로 저장.
3. restore: 중앙 API가 만든 새 자식을 별도로 시작해2→4step, baseline과 결과 비교.

각 rank의 RWO PVC/PV UID를 관측 후 operator reference에 고정하고, policy에 동일한
storage_id의 write grant를 등록한다. 최초 bootstrap에는 UID를 만들어 넣지 않는다.
manifest/hash와 보고의 rank/progress/producer를 결합한 기존 Restorable barrier를 사용한다.
저장·복원 후에도 quota/Credit·잔여 시간·정책 검사를 우회하지 않는다.
baseline은 rank당5report, save/restore는3report를 ACK·Retired까지 확인한다.

`user_checkpoint_live_plan.py`는 실제 SDK/source 내용과 상한을 해시하고,
`validate_user_checkpoint_live.py`는 정확한 SHA와 명시 execute가 있어야 외부 작업을 한다.
새 DB·새 scope만 만들며 이미 존재하는 DB/agent는 거절한다. 실패한 실행을 재개하는 옵션은 없다.
기존 CheckpointScope의 PVC pin/probe/UID cleanup을 재사용하고 user configuration 결합만
확장했다. 별도 CPU-only 모드는 DB/GPU를 시작할 수 없도록 분기와 시험으로 제한한다.

## Rendezvous 보완

첫 사용자 scope의 baseline은 통과했지만 save는 이름 조회 경고가 반복된 뒤 중앙
TimedOut/ReleaseVerified로 확정됐다. 이 결과를 Succeeded로 바꾸거나 예산을 늘리지 않는다.
headless DNS의 Pod endpoint 의존성을 줄이도록 새 사용자 training manifest를
ClusterIP Service로 변경했다. [Kubernetes DNS 문서](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/)의
일반 Service/Headless Service 주소 차이와
[PyTorch static rendezvous 구현](https://github.com/pytorch/pytorch/blob/main/torch/distributed/elastic/rendezvous/static_tcp_rendezvous.py)의
rank0 서버 역할에 근거한다. 관측 경고만으로 원인이 하나라고 확정하지 않는다.

API에서 배정한 유효 주소를 `service_cluster_ip`로 journal에 기록한다. 현재 service
UID/spec/IP 불일치, loopback/unspecified/multicast/link-local은 거절한다. 외부 Service
노출은 허용하지 않는다. 재시작은 같은 UID/IP를 재검증한다. 이미 보존한 headless manifest는
기존 방식으로 읽고 정리할 수 있으며 동결 legacy DDP/Volcano 코드에는 변경이 없다.

## 실측 범위와 남은 작업

독립 저장소 scope `8321a012ab`의 두 워커 RWO fsync/read-back/new-Pod remount4건은
통과했고22bootstrap·PVC/PV/Longhorn volume·SA를 정리했다.
첫 사용자 scope `8321b012ab`은 baseline 성공/save 시간초과, 두 hold Released,
119,000μC·CPU119,000,000 millicore-ms·GPU0이었다. 원본·Expired report와 실패 결과를
보존하고21bootstrap/저장소/SA를 회수했다. API만 사후 확인을 위해 재개했으며 worker/agent는
재개하지 않았다. 새 scope `8321c012ab`의 ClusterIP 재시험은3attempt 모두
Succeeded/ReleaseVerified다. 양 rank baseline1.875, 저장1.5, 복원1.875이며
새 Pod에서 복원했고 남은41,000ms를 적용했다. 정상보고는 rank당5/3/3개씩 Complete/Retired,
저장·복원의 checkpoint barrier는 Restorable이다.3hold Released/잔여·보류0,
86,000μC·CPU86,000,000millicore-ms·GPU0을 확인했다.

이 수용은2노드·60초의 CPU 프로파일에 한정한다. GPU/NCCL·복잡한 optimizer/RNG·선점
자동복원·노드 손실·CSI HA·운영 장기 실행 수용으로 확대 해석하지 않는다.
Longhorn package/kernel/NFS/multipath 경고 및 호스트 파일시스템 수리 완료 여부는 별도다.

| 티켓 | 현재 작업 | 다음 검증 기준 |
|---|---|---|
| UW-TRAIN-STORAGE-PREP | 전용 RWO 실제4probe 통과 | 환경 변경 시 새 UID와 실제 mount 재확인 |
| UW-TRAIN-LIVE-CP | CPU baseline/save/restore 실제 수용 | 완료: 성공/전체 반환·새 Pod 복원·Credit/보고 일치 |
| UW-TRAIN-GPU-CP | 후속 | 실제 GPU 점유/호환 확인 후 사용자 프로그램 baseline/save/restore 수치·회계 일치 |
| UW-SERVING-LIVE | 후속 | 사용자 LWS 추론 실행·실제 모델 호출·중지·장애·Credit 일치 |
| AUTH-02/03/04 | provider 미정, core 구현 | 실제 SSO·운영 bootstrap·CLI 로그인/갱신 |
| OPS-01 | 후속 | 배포/upgrade·backup/restore·HA·장기 실행과 장애 조합 |
