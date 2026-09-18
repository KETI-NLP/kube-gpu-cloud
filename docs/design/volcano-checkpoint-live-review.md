# Volcano checkpoint 실제 시험 준비 — v0.56

**상태: 오프라인 계획 작성, 클러스터 읽기 조사 완료. 설치·볼륨 쓰기·GPU 실행은 아직 하지 않았다.** [제품 계약](volcano-checkpoint-contract.md), [생성기](../../scripts/plan_volcano_checkpoint.py).

## 확인한 환경

개발 호스트 `san-Precision-5820-Tower`와 실행 클러스터 test_cluster/local은 별개다. 2026-09-18T17:02:59Z 읽기 조사에서 cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, Kubernetes v1.35.5+rke2r2, CSI `driver.longhorn.io`, 기존 PV/PVC 각0개를 확인했다. 원본 `.local/serving-v056/storage-survey.json`.

Longhorn의 workstation1·spark-6bd6 Ready/Schedulable 및 disk Ready/Schedulable은 True다. 그러나 workstation1의 nfs-common 누락·kernel 설정 확인 실패, spark의 dm_crypt 미로드, 두 노드의 Multipathd 경고가 있다. 이 상태만으로 RWO mount/fsync/재마운트 성공을 단정하지 않는다. RWX나 암호화 볼륨을 요구하지 않으며 host 설정·패키지를 자동 수정하지 않는다.

Longhorn 보고 storageAvailable은 workstation1 43,725,619,200bytes, spark 3,871,132,876,800bytes다. 이는 이번 저장소 조사 시점의 Longhorn 값이다. container image filesystem 공간의 새 검사가 아니므로 기존 실제 GPU 추론용 image pull 공간 문제의 해결 증거로 사용하지 않는다. workstation2는 계산 실행 대상에 포함하지 않는다.

## 검토 가능한 범위

새 tag `5619a012ab`, namespace `gpu-platform-dev-p-voltrain-5619a012ab`, Queue `gp-voltrain-5619a012ab`, StorageClass `gp-voltrain-cp-5619a012ab`, PVC `checkpoint-r0/r1`을 계획했다. 기존 v0.55 완료 scope/DB는 재사용하지 않는다.

1. 기존 bootstrap15개에 저장소 quota(2PVC/requests.storage2Gi)를 추가하고 **시험 전용 StorageClass1개·RWO1Gi PVC2개**를 추가한다. 기본 StorageClass는 바꾸지 않는다. 새 class는 Longhorn replica2/Immediate/Delete이며 물리 공간은 replica·filesystem overhead를 포함하므로 논리2Gi와 같다고 가정하지 않는다.
2. PVC/PV가 실제 Bound된 후 생성 응답·GET의 namespace/claim/PV UID를 확인한다. generator에 그 binding을 입력하면 named PVC get·자기 namespace Pod log get Role/Binding과 **실제 PV 이름 두 개만 get**하는 ClusterRole/Binding4개를 만든다. wildcard/PV list/Secret/Pod exec·RBAC 쓰기 권한을 agent에 주지 않는다.
3. 생성 전 plan은18객체이며 실제 pin 후22개 명시 객체, controller 생성 PV2개는 별도로 추적한다. `execution_enabled=false`는 항상 유지한다. 실제 UID를 입력했어도 plan만으로 실행을 승인하거나 저장소 검증을 통과한 것으로 표시하지 않는다.
4. CPU storage probe는 rank당 쓰기·새 Pod 재마운트 읽기 각1회, 최대4Job, Job당120초/GPU0. 소유한 작은 marker의 fsync·재읽기·원자 공개를 검사한다. 새 볼륨 밖의 파일이나 기존 cache를 삭제하지 않는다.
5. GPU 시험은 baseline/save/restore **최대3attempt/6rank Job·동시GPU2**, workload당최대60초다. restore는 source의 확정 잔여시간만 사용한다. 새 시험 DB의 내부 예산1,000,000μC이며 기존 가격의GPU-ms를 차감한다. setup 직전 controller4개 UID·고정 두 노드 UID/Ready·현재 가용 request/cache와 저장소 상태를 다시 검사한다.

현재 저장된 `.local/serving-v056/live-review-plan.json`은 `NeedsObservedStorageBindings`, hash `b86e79b78cb40236073bd2fc2af28b3176dee214c80710850207639dc1258a92`다. 미확인 claim/PV UID를 추정해 채우지 않았다. 실제 준비/실행/정리 orchestrator와 CPU probe manifests는 다음 T-VOL-02c 구현물이며, 이 plan 파일을 그대로 apply하는 실행기는 아직 제공하지 않는다.

## 통과·보존 기준

- 저장소: 소유 PVC/PV UID·claimRef·Longhorn driver·Bound 확인, 두 노드 쓰기/재마운트 byte 동일성. 실패하면 GPU 시험을 시작하지 않는다.
- 실행: baseline6step과 save2step→restore4step의 model/optimizer/scheduler·CPU/CUDA/Python RNG 결과 동일성, 동일 rank/world, 양 rank checkpoint receipt 및 manifest/hash 확인.
- 보고: save rank별3건, restore rank별5건 ACK, source/Pod/seq 중복 효과0, 수집기 재시작 후 전달 지속. 로그 누락은 미확인/오류로 남기며 Complete를 합성하지 않는다.
- 정책·회계: 새 부모/자식 ID, 현재 ACL/quota, 확정 잔여시간 한도, 별도 hold, 각 실제 사용량과 프로젝트 합계, ledger 재전달 불변, 모든 예약/hold0.
- 정리: 확인된 전체 rank 반환과 artifact/보고 증거 확보 뒤, 그 시험의 Job/Pod/Service/PodGroup·PVC/PV·권한·namespace/Queue/StorageClass를 UID 조건으로 삭제·404 확인한다. Longhorn controller가 만든 볼륨도 소유 PV와 연결해 잔여 여부를 확인한다. Secret/과거 DB/기존 자원을 임의 정리하지 않는다.
- 중단: 생성 응답 미확인, source UID 교체, shard/manifest 불일치, 반환 Unknown이면 evidence와 원장/hold를 보존하고 강제 finalizer 제거·환급·추가 attempt를 하지 않는다. 동일 사고를 정리하기 위해서만 그 시험 DB를 재개하며 schema 재적용 없이 원래 grant를 유지한다.

실제 GPU checkpoint 지원으로 완료 판정을 올리는 시점은 이 수용 결과가 확보된 후다. 현재 구현·격리시험 성과와 구분한다.
