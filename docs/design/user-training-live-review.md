# v0.81 사용자 CPU 학습 수용 범위

2026-09-21 KST. [checkpoint 이후 작업](status.md)의 UW-TRAIN-LIVE 첫 단계다. 개발 호스트 `san-Precision-5820-Tower`와 실행 클러스터를 구분한다. 사용자 지시의 테스트 클러스터·CPU 시험 범위에서 기존 Volcano/LWS 설치를 재사용한다.

## 확인된 환경과 분리한 수용

00:33 KST Kubernetes GET에서 workstation1/amd64와 spark-6bd6/arm64의 기존 UID, Ready=True·압력=False·schedulable, cached PyTorch digest, Volcano/LWS 네 controller Ready1을 확인했다. workstation2는 control-plane/etcd이며 scheduling 금지 상태를 유지한다. Longhorn의 workstation1 RequiredPackages/NFS/KernelModules 경고가 남고 PV는0개다. 과거 SSD 오류 해소와 실제 PVC mount/내구성은 확인하지 않았다. CPU의 작고 폐기 가능한 계산 시험과 영구 저장소·GPU 수용을 구분한다.

## 실행할 구체적 범위

`scripts/validate_user_training_live.py`는 기본 plan-only이며 `--execute --expected-plan-sha256`와 명시 kubeconfig·기존 설치 기록을 모두 받아야 실행한다. 검토 계획은 `.local/workloads-v081/plan/plan.json`, tag `8121a012ab`, SHA-256 `986e24f93d99805323973a9bd5ff0c68dc95af6ebda465fcb01e672cdd896e0a`다.

- 새 namespace `gpu-platform-dev-p-voltrain-8121a012ab`, 새 Queue `gp-voltrain-8121a012ab`.
- bootstrap15개: Namespace1, SA2, Role/Binding 각각2, ClusterRole/Binding 각각2, ResourceQuota1, LimitRange1, NetworkPolicy1, Queue1. 기존 자원을 채택하거나 변경하지 않는다.
- namespace/Queue CPU2·RAM4Gi·GPU0·동시 Pod/Job2. rank별 CPU1·RAM2Gi·process1·GPU0, 최대60초. target2와 target3의 두 시나리오를 순차 수행한다. 합계2attempt/4rank Job, 각 attempt에 Service/PodGroup/NetworkPolicy가 추가된다.
- 기존 cached PyTorch digest를 아키텍처별로 고정하고 imagePullPolicy=Never를 사용한다. PVC/hostPath/privileged/host network·디스크 작업·이미지 다운로드·GPU 실행은 없다. workload에는 API credential을 주지 않는다.
- 사용자 argv에 실제 SDK 원본과 작은 CPU/Gloo 학습 프로그램을 압축해 포함한다. torchrun의 Python `-c` 실행으로 전달하며 runtime pip 설치나 원격 코드 다운로드는 하지 않는다. 이 방식은 수용용 사용자 프로그램 전달이며 일반 제품 사용자의 모델/argv를 대체하지 않는다.
- 새 개발 DB와 API/CLI·worker·agent를 사용한다. 과거26개 DB를 열거나 migrate하지 않는다. 내부 Credit1,000,000μC와 계층별 예산, CPU에만 비영 요율을 설정한다.

## 검증과 실패 보존

각 rank는 CPU Linear model·SGD를3step 실행한다. 서로 다른 입력의 gradient를 DDP/Gloo로 평균내므로 두 rank가 target2일 때 weight1.75, target3일 때2.625로 일치해야 한다. 두 실제 node·Pod UID, 전체 성공/반환, rank별4개 SDK 보고와 중앙 ACK/retirement, API/CLI progress, GPU-ms0·양 rank CPU 사용량·Credit hold 반환/Charge 합계를 확인한다.

시험 전 두 node의 현재 가용 request·압력·UID·캐시·controller·DNS를 재검사한다. scope별 UID와 생성 intent를 기록한다. 정상일 때만 제품 cleanup 후 Job/Pod 부재를 확인하고 namespace→새 cluster RBAC/Queue를 UID 조건부 삭제하며404와 SA token401을 확인한다. 실패/Unknown이면 API/worker/agent/새 DB를 정지하고 scope·journal·원장·로그를 보존한다. 기존 Unknown을 강제 반환하거나 finalizer를 제거하지 않는다.

이번 scope의 checkpoint=none은 의도적이다. 성공해도 CSI checkpoint 복원, 실제 GPU, 취소/timeout/rank 손실 전체 수용 완료로 기록하지 않는다. 후속은 Longhorn host prerequisite·디스크 건강 증거 확인, 승인된 rank별 PVC에서 별도 파일 저장/재개·실제 사용자 모델 결과·정산 검증이다.


## 초기 설정 실패와 수정 재시험

첫 scope는 bootstrap15개 생성 후 새 DB의 pool ID 불일치로 policy 등록에서422를 반환했다. 사용자 Job/Pod는0개이며 실패 DB·API 로그를 보존했다. pool을 기존 초기 fixture의 experimental-ddp ID로 고정하고 새 DB에서 정책/명세 등록 회귀 시험을 추가했다. 첫 scope는 UID와 Job/Pod 부재 확인 후 정리한다.

수정 계획은 `.local/workloads-v081/plan-fixed/plan.json`, tag `8121b012ab`, SHA-256 `8434bb35e86bd6cccd2e633b3cd062504fd2c1a97c96be7189ca4d7e0618ba84`다. 동일 CPU2/RAM4Gi/GPU0/PVC0,2attempt/4rank Job 상한이며 새 scope와 새 DB에서 수행한다. 첫 시도는 Job0이므로 총 Job 상한은4개를 유지한다.

## inventory 경계 수정 계획

두 번째 시도는 user start 후 agent inventory가 bootstrap의 `default-deny` NetworkPolicy를 UnjournaledObject로 격리했다. 생성 intent 전 차단되어 rank Job/Pod0, API outcome=Failed·ReleaseVerified였다. 사후 agent SSR/GET 재검사에서 신원·참조는 정상임을 확인했다. journal quarantine을 우회하지 않고, 기존 사용자 CPU 범위와 동일하게 bootstrap NetworkPolicy를 없애고 제품이 생성하는 attempt 전용 NetworkPolicy를 사용한다. 제품은 policy 검증 후에만 rank Job을 만든다. 빈 inventory 검사도 submission 전에 추가했다. 두 초기 scope는 모두 생성 UID만 삭제하고404/SA401로 정리됐다. 실패 DB와 journal은 보존했다.

해당 재시험 계획은 `.local/workloads-v081/plan-inventory/plan.json`, tag `8121c012ab`, SHA-256 `ba25d3070f160b5556f3db58a9b90be84f6c4d5af776a05fbc3200a4c52a2a09`다. **bootstrap14개**이며 Namespace/SA/RBAC/quota/LimitRange/Queue는 동일하고 기본 NetworkPolicy1개만 제외했다. 실행의 각 attempt가 자체 NetworkPolicy1개를 만든다. 기존 두 시도 Job0이므로 전체 합계 Job4·동시2·CPU2/RAM4Gi/GPU0/PVC0·attempt60초 상한은 변하지 않는다. 수정 후17개 사전 시험을 통과했다.

## DNS 경로·실행 중 증거 보존 재시험

C 시도의 rank2개는 서로 다른 worker에서 실제 시작했으나 Job DeadlineExceeded/exit137로 종료됐다. 중앙 상태는 Failed/ReleaseVerified다. 종료 후 kubelet 로그를 회수하지 못해 계산/통신 지연의 원인을 확정하지 않았다. Endpoint가 종료 후 비어 있는 관측만으로 실행 중 장애를 단정하지 않는다.

다음 계획 `.local/workloads-v081/plan-dns/plan.json`, tag `8121d012ab`, SHA-256 `3c9bd95964559c184ca82f358c4bf0d42da8a7ced80687e325a124c951572d84`는 DNS Service뿐 아니라 동일 Service UID 소유 EndpointSlice의 Ready 주소를 확인해 TCP/UDP53만 허용한다. 관측 IP는 Service10.43.0.10, CoreDNS10.42.0.126/10.42.2.123이며 실행 직전 재검증한다. DNAT 경로 호환성 보강이며 이전 실패 원인이 DNS였다고 확정한 것은 아니다. namespace 간 일반 통신 허용은 추가하지 않는다. 실행 중 Pod 상태·로그를2초 간격으로 보존한다.

D 범위는 동일 bootstrap14개·동시2rank·CPU2/RAM4Gi·attempt60초·GPU0/PVC0이며 최대4Job을 추가한다. 이번 세션 누적 실제 Job 상한은 C의2개를 포함해 **6개**다. A/B는 Job0이다. C의 terminal 증거를 보존하고 제품 UID 조건부 cleanup/부재 확인 후 D를 시작한다. 관련 사전 테스트24개를 통과했다.


## 최종 결과

D의 두 시나리오 모두 수치 결과·종료/반환·보고·Credit을 통과했다. 누적 Job6개와 bootstrap scope4개는 모두 회수했고 신규 DB4개도 정지했다. [수용 결과와 다음 티켓](user-training-live-validation.md) 및 [검증 JSON](../evidence/user-training-live-2026-09-21.json)을 따른다. C의 원인 미확정·스토리지 건강 미확인 한계는 유지한다.
