# v0.66 — 독립 live witness·전체 UID graph 검증

후속 v0.67: [전용 reader/observer HTTPS provider·신원/권한 검토](serving-provider-contract.md)를 연결했다. 실제 runtime 측정기는 여전히 없으며 기본 serving/launch gate는 유지한다. 아래는 v0.66 검증기 계약이다.

2026-09-19, R-04c3b4a. [파일 catalog](serving-catalog-contract.md)의 witness port에 Kubernetes 읽기·독립 runtime 서명 검증을 연결했다. 기본 서버에는 활성화하지 않는다. 실제 모델을 측정하고 서명하는 운영 observer, 전용 읽기 SA의 실제 권한 수용, 외부 최신 key/epoch 대조는 아직 없다. 합성 서명 시험은 실제 GPU 추론 수용이 아니다.

## 경계와 구성

`ServingGraphReader(upstream)`는 `get(path)`만 사용한다. 고정 group의 namespace 두 개(kube-system UID를 cluster 신원으로 사용), node 두 개, LWS 한 개, StatefulSetList·PodList를 읽는다. snapshot당 7회이며 list당 최대128객체·응답당1MiB이다. pagination/remainingItemCount가 있으면 전체 관계가 미확정이므로 실패한다. URL·kubeconfig·키·credential을 사용자 API에서 받지 않는다.

`IndependentServingWitness(graph, attest, current)`는 catalog의 `(configuration, group)` callback이다. graph는 Kubernetes 읽기이고, `attest(challenge)`는 별도로 수용한 실제 runtime 측정 주체다. current는 운영자가 승인한 로컬 authority를 반환한다. 모든 graph/attest I/O는 기존 등록/호출의 DB transaction 밖에서 수행한다. resolve·DB transaction 안의 catalog 검사는 기존 로컬 파일 검증을 유지한다.

운영 composition 예시는 다음과 같다. `approved_read_only_tls_provider`, `accepted_runtime_observer`는 아직 배포/수용되지 않은 의존성이다. 이 예시는 실행 가능한 기본 배포 설정이 아니다.

```python
graph = ServingGraphReader(approved_read_only_tls_provider)
authority = FileWitnessAuthority("/operator/serving-witness-authority.json")
witness = IndependentServingWitness(graph, accepted_runtime_observer.observe, authority)
catalog = FileBackendCatalog("/operator/serving-catalog.json", witness)
```

실제 composition은 reader·observer·engine credential과 역할을 분리하고, reader의 namespace·node GET 및 scoped LWS/StatefulSet/Pod 읽기만 허용했음을 검토해야 한다. 이번 제품 코드는 transport 권한 자동 등록/검증이나 observer를 설치하지 않는다. 시험의 loopback 서버와 키는 이 권한 검토를 대신하지 않는다.

## 데이터·검증 순서

| 자료 | 결합/규칙 |
|---|---|
| authority root `serving-witness-authority-v1` | source_id, epoch, 공개키, profile_id, configuration_sha256, capability_acceptance_sha256, valid_until. 사용자 업로드가 아닌 운영자 신뢰 root |
| graph snapshot | namespace/node UID·resourceVersion, 선택된 전체 owner graph의 각 객체 UID·resourceVersion·원문 digest, rank0/1의 Pod/node UID·containerID·restartCount·실제 imageID digest |
| challenge `serving-live-challenge-v1` | 매 호출 새 256-bit nonce, 정규화 EngineConfiguration digest, graph digest. 예상 모델/rank 값을 측정 증거인 것처럼 공급하지 않음 |
| envelope `serving-live-witness-v1` | source/epoch·nonce·config/graph digest·observed_at·정렬된 rank0/1. 각 rank는 Pod/node/container/restart/image와 model_sha256 포함 |
| signature | Ed25519 원본 JSON, domain `gpu-platform:serving-live-witness:v1` 뒤 NUL. 수용/종료/사용량 서명과 혼용 금지. envelope16KiB 이하 |
| 반환 | 기존 witness 다섯 필드 group_id/LWS UID/정렬 Pod UID/model/독립 observed_at. raw graph·서명·root·credential은 사용자 응답에 없음 |

1. 현재 authority의 profile/config digest·만료와 group deadline을 확인한다.
2. 전체 graph를 읽고 고정 config/group의 cluster·namespace·node·LWS 신원을 대조한다.
3. namespace scope annotation, node architecture·Ready/pressure/taint, LWS manifest·generation·ready 상태를 확인한다. Node Ready는 디스크 건강 수용을 대체하지 않는다.
4. controller owner의 UID뿐 아니라 apiVersion/kind/name을 끝까지 추적한다. LWS→StatefulSet→leader Pod→worker StatefulSet→worker Pod 관계를 허용한다. 충돌/순환/삭제 중 조상·중복 UID·orphan label·애매한 하위 객체·추가 Pod는 실패한다.
5. 정확히2 Pod·2 node·rank0/1·같은 template revision·현재 컨테이너 generation을 확인한다. Pod의 image/command/args/resources/securityContext/volumeMounts는 고정 manifest와 대조하고 추가 sidecar/init/ephemeral container를 허용하지 않는다. 태그뿐인 imageID, 중복 Ready 조건, 잘못된 restartCount는 실패한다.
6. challenge에 대한 독립 측정 서명을 검증한다. 모델 checksum은 각 rank의 실제 로드된 모델을 측정한 증언이어야 한다. `/models`, Pod Ready, image label 또는 config 파일 digest를 그대로 서명하는 구현은 수용하지 않는다.
7. graph를 다시 읽어 digest가 같고 현재 authority가 그대로인지 대조한다. 전체 wall/monotonic 경과5초 이하·관측 시각이 시작 이후/미래 아님·현재 group/authority 기한을 확인한다. 이 기한은 늦은 결과 거절 기준이며 외부 callback을 강제로 중단하는 기능은 아니다. 각 transport도 자체 I/O 기한을 가져야 한다.

두 snapshot은 Kubernetes 원자 transaction이 아니며 snapshot 이후의 물리 상태를 영구 보증하지 않는다. invocation의 기존 전송 전/후 witness·권한/기한 재검사를 함께 사용한다. 이 증거는 내구 request tombstone이나 GPU allocation 반환 증거가 아니다.

## 운영 키·회수·복원

root는 절대경로·현재 OS 사용자 소유의 private regular file이며 O_NOFOLLOW·16KiB 제한과 중복 JSON key 검사를 적용한다. 최초 바이트를 고정하고 변경/삭제/권한 오류/만료를 읽을 때마다 검사한다. 한 번 감지한 무효화는 해당 인스턴스에서 latch하여 파일 원복만으로 재활성화하지 않는다. 새 source/epoch로 교체할 때는 새 독립 수용 검토와 새 인스턴스 구성이 필요하다.

`capability_acceptance_sha256`는 운영자의 검토 기록 참조다. 코드가 그 자료의 의미나 측정기의 능력을 자동 증명하지 않는다. 사용자 hash·boolean으로 key를 등록하는 API는 없다. root까지 오래된 backup으로 복원하고 프로세스를 재시작하면 이 로컬 검사만으로 최신 epoch를 알 수 없다. 외부 최신 승인/철회 기록 대조가 필수이며 자동 재활성화 절차는 미수용이다.

오프라인 CLI는 `python -m gpu_platform.entrypoints.serving_witness schema`와 `review --config /absolute/path.json`이다. review는 `TrustRootConfigured`, `runtime_measurement_verified=false`, `launch_authority=false`를 반환한다. 서명 생성·원격 접속·DB 변경·등록·GPU 실행을 하지 않고, 오류에 파일 내용/비밀을 출력하지 않는다.

## API·상태·권한·회계 호환성

새 HTTP API/DB migration은 없다. 기존 backend 등록·scoped invocation credential·호출 API에 trusted composition으로 연결한다. 등록/전송 전 실패는 sanitized503이며 새 backend/호출 의도를 기록하지 않는다. 전송 후 확인 실패는 기존 Unknown·결과 보류 경로로 간다. 동일 key를 재전송하지 않고 unresolved slot을 유지한다. 키 원복/재구성은 그 slot을 해제하지 않는다.

기존 principal/project/관리자 revision·current registry·deadline 검사는 유지한다. 요청 본문/응답 삭제·독립 종료 receipt와 Credit/원장/예약/할당에는 새 효과가 없다. 물리 cancellation, 내구 request fence, GPU 반환/정산은 [요청 복구 계약](invocation-recovery-contract.md)의 별도 수용에 종속된다.

## 요구사항·검증·후속

| 티켓 | 검증 기준/상태 |
|---|---|
| R-04c3b4a | 로컬 reader+검증기·root 회수·offline CLI·기존 API 연결 구현. [단위/경계 시험](../../tests/test_serving_witness.py), [DB/TLS 통합](../../tests/test_serving_witness_integration.py), [최종 증거](../evidence/serving-witness-2026-09-19.json) |
| R-04c3b4b | 실제 observer의 rank별 로드 모델/이미지/generation 측정 방식·전용 read-only SA·key 소유/독립성·현재 epoch 조회 운영을 검토하고 CPU 모의 후 실제 GPU로 수용. echo 측정기는 금지 |
| R-04c3b4c | 실제 엔진 내구 request fence/tombstone provider capability·지연 전송/재시작/관측 단절/rollback 수용. 지원 미확인이면 복구 기본 비활성 유지 |
| R-04b-GPU | [workstation1 건강/새 UID](workstation1-rebuild-handoff.md), controller 배치·GPU/runtime preflight 이후 모델/rank·생성·worker 복구·정리 실제2노드 수용 |
| 운영 gate | 외부 최신 epoch/journal 대조·allocation/deadline/fencing·반환/정산·OIDC/HA/ETA·retention 별도 수용 |

FR-02/03/05/07/14/15/16/26/49/50/87, NFR-01/03, UR-02의 제한 구현 증거다. 원본268요구행과 전체 운영 완료 상태는 올리지 않는다. 다음 세션은 [현재 상태](status.md)에서 이어간다. 이번 실행 클러스터 접속/변경/GPU 작업은0이며 workstation1 디스크 복구 상태도 새로 확인하지 않았다.
