# Volcano checkpoint 실제 수용 — v0.57

2026-09-19 KST, 기반 `af66557`. [v0.56 제품 계약](volcano-checkpoint-contract.md), [검토 범위](volcano-checkpoint-live-review.md)를 실행 가능한 T-VOL-02c로 연결한다. 개발 호스트와 test_cluster의 두 실행 노드를 구분하며, 이번에는 새로운 tag5619a012ab scope와 새 임시 DB만 사용한다.

## 실행기와 경계

[저장소 실행기](../../scripts/volcano_checkpoint_scope.py)는 전용 bootstrap·StorageClass·PVC를 생성하고 실제 PV/Longhorn UID를 보존한다. PVC/PV Bound·claimRef·namespace·전용 class·RWO·driver를 대조하며 agent에는 관측한 PVC/PV 이름만 get을 허용한다. 실제 허용/거절 HTTP 조회를 수행한다. 생성 전 GET/dry-run, 생성 전 Uncertain intent와 생성 응답 UID를 기록한다. 응답 유실이나 기존 이름은 자동 재생성·채택하지 않는다.

CPU probe는 고정된 두 노드와 이미 존재하는 digest 이미지, 비root/읽기 전용 rootfs·토큰 없음·GPU0·100m/128Mi·120초·재시도0을 사용한다. rank마다 자신의 RWO 볼륨에 작은 고유 marker를 fsync·원자 rename·디렉터리 fsync하고, 첫 Job/Pod 삭제404 뒤 새 Pod를 띄워 읽기 전용으로 byte/hash를 비교한다. 최대4Job이며 실패하면 GPU 시험을 제출하지 않는다. 실제 PVC mount 기능을 확인하는 시험으로, 저장소 HA나 노드 전원 장애 복구 수용은 아니다.

[GPU 수용 실행기](../../scripts/validate_volcano_checkpoint_live.py)는 기존 checkpoint 비교·보고/ACK 검증 코드를 재사용한다. 명시 Volcano template v3와 capability를 새 identity에 지정한다. 실제 API/CLI·worker·독립 실행 agent·새 프로세스로 재개하는 보고 수집기를 연결한다. 과거 DB를 시작하거나 migration을 적용하지 않는다. 이번 시험은 수집기 프로세스 재시작을 검증하며, 기존 DDP 전용 API 중단/강제 종료 주입기를 Volcano에 잘못 적용하지 않는다.

상한은 동시GPU2, baseline/save/restore 최대3attempt·6rank Job, 부모60초/자식 확정 잔여시간, 내부Credit1,000,000μC다. 단절·권한·회계 격리 회귀시험과 실제 결과를 구분한다. 일반 사용자의 실행 범위를 넓히거나 기존 runtime/SDK/wire의 byte를 변경하지 않는다.

## 판정과 정리

모델 weight·optimizer momentum·scheduler lr/epoch·rank별 RNG draws를 baseline6step과 save2step+restore4step으로 비교한다. 저장본은 양 rank receipt/manifest로 중앙 Complete를 확보하고, 복원은 새 workload/attempt/hold 및 원본 잔여시간을 사용한다. 단계별 보고 개수/순서·ACK·credential 철회·API/CLI 진행률/계보를 확인한다. 각 정산은 ledger GPU-ms와 Credit이 일치하고 예약/보류가 없어야 한다.

증거와 보고 ACK를 확보한 뒤 제품의 정상 cleanup으로 Job/Pod/Service/PodGroup을 정리한다. 해당 시험 PVC를 UID 조건으로 삭제하고 controller의 PV/Longhorn volume 삭제를 확인한 뒤 전용 StorageClass·namespace/권한/Queue를 정리한다. 실제 반환/정산이 Unknown이면 볼륨·증거·보류를 보존하고 finalizer 강제 삭제나 환급을 하지 않는다.

원본은 `.local/serving-v057`에 보존한다. 최종 실행·회귀 결과와 초기 실패 여부는 아래 결과 및 인계 문서에 기록한다. 운영 OIDC/HA·독립 물리 반환·journal 소실·실제 GPU 추론 수용은 별도다.

## 실제 결과

첫 실행에서 CPU4Job와 GPU3attempt/6rank Job를 통과했다. workstation1(TITAN RTX/amd64)·spark-6bd6(GB10/arm64)의 고정 CUDA 학습 profile이며 새 모델 다운로드나 host 설정 변경은 없다. 실제 자료는 [증거 JSON](../evidence/volcano-checkpoint-live-2026-09-19.json)을 따른다.

| 단계 | GPU-ms/μC | 할당 시간 | hold | 보고 ACK |
|---|---:|---:|---:|---:|
| baseline 6step | 57,000 | 29초/60초 | 180,000→Released | 14건 |
| save 2step | 44,000 | 22초/60초 | 180,000→Released | 6건 |
| restore 2→6step | 52,000 | 26초/38초 | 136,000→Released | 10건 |

세 단계 모두 Finished/Succeeded/ReleaseVerified다. 합계153,000GPU-ms/μC, 잔여847,000μC·held/provisional0·GPU/CPU/RAM 예약0이다. 복원 부모의 확정 잔여38초를 새 실행 한도로 적용했다. 양 rank RNG draws는 정확히 같고 model/optimizer/scheduler는1e-6 이내로 baseline과 일치한다. 각각2개 보고 producer가 철회되고 로컬 token이 제거됐다. baseline/save/restore 수집기 snapshot은11/16/17회다. 실제 API 중단이나 ACK 직후 강제 종료 주입은 이번에 추가 수행하지 않았다.

전체52개 기록 자원은 독립 GET에서404다(bootstrap22+CPU Job/Pod8+GPU Job/Pod/Service/PodGroup18+PV2+Longhorn volume2). 해당 Longhorn engine/replica도 남아 있지 않다. SA token401/파일삭제, 기존controller4개 UID/Available1 유지, 보존22+신규1 PostgreSQL23개 정지를 확인했다. 이 tag/namespace/DB는 완료 이력이며 재제출하지 않는다. 별도 과거 Unknown workload는 변경하지 않았다.

관련 고유139시험(신규18)·전체1,967개 수집, ruff/format351파일·제품mypy221소스/새도구2개·6wheel266자료·고정45파일·기존 OpenAPI/schema034 유지 검증을 통과했다. 전체 시험/원격 CI 실행 결과는 아니다. 실제 실행 후 시험기의 process stop/cleanup 오류를 retained_for_review로 보존하는 경로를 보강하고3개 단위시험을 통과했다. GPU 시험 재실행은 없다.

## 다음 구현

[C-OBS 중앙 ACK 계약](observation-ingest-contract.md)의 C-OBS-01/02를 다음 큰 묶음으로 구현한다. 원본·등록·session·receipt 저장 transaction, source 전용 서명/권한·멱등 API/client, 로컬 outbox 재시작과 receipt 조회, API/CLI 조사 조회를 연결한다. 동시 중복·응답 유실·tail rollback·서명/domain/epoch/node/boot·다른 tenant 거절 및 기존 quota/Credit 원장 불변이 검증 기준이다. 실제 node authority 설치나 물리 반환 보장으로 승격하지 않는다. journal 소실 복구·terminal 로그 내구 보존은 해당 출처 계약과 연결해 별도로 수용한다.
