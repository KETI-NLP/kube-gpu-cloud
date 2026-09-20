# v0.82 사용자 CPU 학습 장애·재시작 시험 검토

2026-09-21 KST, 기반2ce0b0a. 기존 사용자 승인인 테스트 클러스터·CPU 시험 범위에서 진행한다. 개발 호스트의 새 DB/API/worker/agent와 실행 클러스터를 구분한다. 기존 DB30개는 시작/migrate하지 않는다. 장비·스토리지 건강은 Ready 관측만으로 보증하지 않는다.

계획은 `.local/workloads-v082/plan/plan.json`, tag `8221a012ab`, SHA-256 `ddc056be9d4f86193e454d87d65cf0c0912d5d665be5fed544aba4a46bb466ae`다. `validate_user_training_fault_live.py`는 기본 plan-only, 명시 execute/kubeconfig/stack record/계획 SHA가 모두 있어야 변경한다.

- 새 namespace `gpu-platform-dev-p-voltrain-8221a012ab`·Queue `gp-voltrain-8221a012ab`와 bootstrap14개를 생성한다. 각 attempt의 Service/PodGroup/NetworkPolicy·2rank Job을 기존 제품 경로로 생성한다. 기존 객체 채택/변경은 하지 않는다.
- 총4attempt/8Job, 동시2Pod·CPU2·RAM4Gi·각 attempt60초·GPU0/PVC0. 아키텍처별 기존 cached PyTorch digest와 imagePullPolicy=Never를 유지한다. 이미지 설치/다운로드·host 변경·디스크 작업은 없다.
- API 취소→Cancelled, native deadline→TimedOut, 사용자 rank1의 의도적 예외→Failed, 개발 호스트 agent 프로세스 SIGKILL/새 프로세스 재개→Succeeded를 기대한다. 노드/기존 controller/다른 작업에는 장애를 주입하지 않는다.
- 두 worker UID·압력/taint·자원 request 여유·cached image·Volcano/LWS UID/Ready·인증된 DNS Service/EndpointSlice를 실행 직전 재검사한다.
- 실행 중 실제 CPU/Gloo collective marker와 SDK 보고를 수집하고, 재시작 전후 Pod UID가 그대로인지 확인한다. 각 작업 전체 rank 종료·물리 반환·Credit/원장/예약을 검증한다. 로그 소실 시 완료를 추정하지 않고 증거를 보존한다.
- 성공 종료의 sealed 보고는 Complete, 강제 종료의 unsealed/로그 불완전 보고는 보존 후 Quarantined로 명시 retirement한다. 이것은 workload 실패/시간 초과를 성공으로 바꾸지 않으며 보고 권한을 회수한다. local spool/raw source를 GC하지 않는다.
- Finished/ReleaseVerified·보고 ACK/retirement·원본 보존 후 제품 UID cleanup을 수행한다. Job/Pod 부재 확인 뒤 namespace와 새 cluster RBAC/Queue를 삭제하고404/SA401을 확인한다. 실패/Unknown이면 scope·journal·DB를 보존하고 local 프로세스만 정지한다. finalizer/Unknown 강제 해제는 하지 않는다.

이 시험은 장애/재시작 CPU 경로 수용이며 GPU·checkpoint/CSI·node loss·네트워크 분할·장기 ETA SLA/운영 HA 수용이 아니다.

## 조기 재시작 경계와 확정 Running 재시험

A scope에서 취소·기한·rank1 예외는 기대 결과와 전체 반환을 확인했다. 마지막 SIGKILL은 두 Pod가 Running인 것만 확인하고 중앙 시작 ACK 전에 실행됐다. 시작 허용시간을 넘겨 중앙 StartWindowExpired/Cancelled·ReleaseVerified로 끝났으며 원래 기대 Succeeded는 충족하지 않았다. 이 실패를 정상 재시작 성공으로 바꾸어 기록하지 않는다. 해당8Job의 원본·보고를 보존하고 Quarantined retirement·4건 회계 확인·UID cleanup을 수행한다. 이번 새 DB의 API만 retirement용으로 다시 열며 worker/agent/workload를 재시작하지 않는다.

추가 범위 B는 `.local/workloads-v082/plan-restart/plan.json`, tag `8221b012ab`, SHA-256 `519bab54642480a970d22972ee9926b4090ceb082cc359e262956a1191ae62a4`다. 새 namespace/Queue·bootstrap14개·새 DB에서 **restart 한 시나리오/2Job**만 수행한다. 세션 합계 최대10Job, 동시2Pod·CPU2/RAM4Gi·attempt60초·GPU0/PVC0은 유지한다. SIGKILL 전 중앙 Running과 양 rank activation_observed·journal/실제 Pod UID 일치를 모두 요구한다. 추가5개 gating/선택 계획 시험을 포함해 plan 시험10개를 통과했다. 시작 기한을 늘리거나 미확인 activation을 성공으로 간주하지 않는다.

## 최종 수용 및 회수

A의3개 기대 시나리오와 B의확정 Running 재시작은 모두 통과했다. A의조기 재시작은 기대 성공 미달·StartWindowExpired/Cancelled로 그대로 보존했다. 합계5attempt/10Job·2scope·bootstrap28객체는 UID cleanup/부재·404/SA401을 확인했다. CPU327,000,000 millicore-ms·Credit327,000μC·GPU-ms0,5hold Released/보류0이며 신규 DB2개도 정지/보존했다. 상세 결과·제약·후속은 [검증 결과](user-training-fault-validation.md)와 [증거 JSON](../evidence/user-training-faults-2026-09-21.json)을 따른다.
