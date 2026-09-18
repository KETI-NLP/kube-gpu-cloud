# 할당 경계 이벤트와 독립 반환 source — 후속 구현 계약

2026-09-18. [v0.45 UID 매핑](device-checkpoint-contract.md)의 후속 설계다. v0.46에서 [합성 event/authority port·내구 journal·CLI](boundary-journal-contract.md)를 구현했다. **실제 이벤트 수집기·provider 배포·중앙 발행은 아직 구현하지 않았다.** 기존 snapshot·서명 source를 이 계약의 완료로 취급하지 않는다.

v0.47에서 [실제 source 조사](allocation-source-review.md)와 [설치 영향 검토](allocation-source-install-review.md)를 완료했다. container ID 선행·callback/세대 문제는 [v2 설계](allocation-lifecycle-v2-design.md)로 보완하며 실제 authority 설치/수용은 계속 미완료다.

## 출처 판단과 결정

현재 PodResources에는 UID/경계 시각이 없고 device checkpoint에는 UID가 있지만 경계 시각이 없다. 실제 checkpoint에 현재 API Pod 목록에서 찾을 수 없는 UID가 남아 있었다. mtime·첫 관측·CRI 시작/종료·NVIDIA 프로세스 소실로 할당 시간을 역산하지 않는다.

[Device-plugin v1beta1](https://github.com/kubernetes/kubelet/blob/v0.35.5/pkg/apis/deviceplugin/v1beta1/api.proto)의 ContainerAllocateRequest는 device ID를 받지만 Pod UID를 전달하지 않으며, 이 서비스에는 대칭적인 release RPC가 없다. 따라서 Allocate proxy의 호출 시각만 기록하는 방법은 group/Pod 소유권과 종료 증거를 해결하지 못한다. [kubelet device manager](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/cm/devicemanager/manager.go)는 UID 매핑을 내부에서 관리한다. 이 사실만으로 현재 노드에서 경계 이벤트를 외부에 제공한다고 가정하지 않는다.

**결정:** 관측 프로필과 독립된 `AllocationBoundarySource` port를 두고, 명시적으로 검증한 물리 할당 authority만 구현체로 연결한다. 우선 Python에서 이벤트의 내구 저장·검증·중단 복구 계약을 구현한다. 실제 provider는 UID와 장치 접근권을 함께 통제하는 지점을 조사한 뒤 설치 검토서를 작성한다. kubelet 변경/새 privileged provider 배포는 기존 Volcano/LWS 설치 범위와 별개다. 원본 이벤트 없는 과거 Unknown의 소급 종료는 허용하지 않는다.

## 이벤트·데이터 모델

새 source에는 `source_id`, `source_epoch`, `key_id`, cluster/node UID·boot, 지원 profile/build, `authority_binding`, 중앙 등록/철회 상태를 고정한다. event는 다음 필드를 가진다. 이름은 후속 구현 시 별도 version1 스키마로 고정한다.

| 필드 | 의미·검사 |
|---|---|
| event_id, sequence, previous_hash | 고유 ID와 단조 연속 chain; 중복 같은 bytes는 같은 ACK, 다른 bytes는 격리 |
| source/epoch/node/boot | 등록된 authority 및 현재 세대; reboot를 자동 이어 붙이지 않음 |
| group/attempt/rank, Pod UID, container generation, device UUID | 명시 부여된 실행 범위와 소유권; 이름/namespace만으로 매핑하지 않음 |
| transition, operation_id, causal_parent | Prepare/Open/RevokeRequested/Close 또는 Gap; 실제 효과와 호출 의도를 분리 |
| source_event_time_ns, monotonic_ns, clock_evidence | 출처 시각·동일 boot 순서·시계 대조; 관측 시각으로 대체 금지 |
| observed_at_ns, raw_sha256, raw_ref | 별도 수신/관측 시각과 제한된 원본 보존; 내용 재대조 |
| authority_result, fence_ref | 장치 접근권 부여/회수 결과 및 독립 witness; 자기 서명만으로 완료하지 않음 |

Prepare는 용량/예산 예약 의도이며 Open을 생성하지 않는다. Open은 authority가 실제 장치 할당을 확정한 지점과 raw 근거가 있어야 한다. RPC 요청/성공·프로세스 시작을 임의로 그 지점으로 지정하지 않는다. Close는 독립 witness가 원래 scope의 사용 종료와 재실행 금지를 확인한 경우에만 유효하다. Gap에는 누락 구간 범위를 남기며 Open/Close를 합성하지 않는다. event time을 증명하지 못하면 Unknown을 유지한다.

## 저장·재전송·회계 상태

| 상태/사건 | 처리 |
|---|---|
| Prepared에서 authority 호출 전 crash | 아직 Open 아님; 내구 의도와 실제 적용 여부 조사 |
| authority 적용 뒤 기록/응답 유실 | Unknown; 재할당/자동 반환 거절, source의 idempotent operation 재조회 |
| Open 이후 중앙 단절 | 로컬 원본·chain 보존, 현재 등록/권한과 별개로 deadline 집행 필요 |
| revoke 요청/Pod 삭제/CRI 종료 | RevokeRequested 또는 Unknown; Close로 승격하지 않음 |
| 독립 fence와 원본 경계·현재 source 확인 완료 | Close 검증 가능; 그 뒤만 중앙 정산 challenge 대상으로 전달 |
| reboot·source 교체·관측 공백 | 기존 hold 보존, 새 epoch 등록/조사; 과거 이벤트를 새 timestamp로 재서명 금지 |

로컬 원장과 effect는 단일 DB transaction만으로 원자화되지 않는다. operation intent/effect receipt·재조회/중복 억제를 사용하는 별도 state machine이 필요하다. 적용 여부가 불명확한 경우 재시도 성공으로 덮어쓰지 않는다. node deadline/fencing authority가 없으면 중앙 단절 중 독립 시간 제한을 보장했다고 표시하지 않는다.

중앙 수신자는 source 등록/철회·서명·raw 재계산·scope/epoch/head·연속 순서·freshness를 검증하고, event와 ACK를 같은 DB transaction으로 저장한다. ACK 전에 source 원본을 삭제하지 않는다. ACK만으로 quota/Credit을 반환하지 않는다. v0.42 usage/release 발행 adapter는 검증된 실제 경계만 사용하고 기존 정수 사용량·독립 정산 승인을 재사용한다. 이 문서는 기존 청구 시작 기준이나 가격 정책을 변경하지 않는다.

## 독립 반환과 권한

호스트의 compute PID만 없는 것은 모든 GPU 사용자의 부재를 증명하지 않는다. graphics/다른 cgroup·다른 container 세대·공유/MIG·host 접근·재시작까지 포함한 provider capability가 필요하다. 현재 nvidia.com/gpu full UUID profile 외 조합은 별도 수용 대상이다. GPU reset·driver 교체·타 workload 종료를 진단 과정에서 수행하지 않는다.

source는 읽기 관측자보다 큰 권한이 필요할 수 있으므로 별도 identity/key와 최소 host/API 권한, 철회 시 동작, 장애 격리, rollback을 설치 검토서에 명시한다. 사용자 kubeconfig를 node authority credential로 재사용하지 않는다. 신뢰된 운영자/호스트 관리자 경계도 명시해야 하며 서명으로 악의적인 root까지 방어한다고 주장하지 않는다.

## 다음 구현 티켓·검증 기준

1. **R-04c2b2b2-event (v0.46 합성 기반 구현)**: Python typed event/authority port·불변 raw store·내구 intent/receipt·연속 chain/재전송 journal. 합성 fixture임을 표시하고 public serving/실제 usage 발행을 열지 않는다. 중복/역순/공백/재부팅/시계 역행/응답 유실·capacity 경쟁에서 Unknown/hold가 보존되어야 한다.
2. **R-04c2b2b3-source-review (v0.47 조사·설계 완료)**: 현재 RKE2/NVIDIA 환경의 지원 가능한 UID-bearing authority와 독립 fence 경로를 조사한다. 정확한 효과 시점·raw API·권한·기존 workload 영향·설치/rollback을 구체화한다. 부적합하면 capability=false로 남기며 snapshot을 대용하지 않는다.
3. **R-04c2b2b3-central**: raw/head/epoch/revocation/freshness/ACK·독립 witness를 중앙에 연결한다. source 단절·철회·늦은 이벤트·한 rank 누락·기록 변조에서 정산/신규 실행이 안전하게 보류되는지 검증한다.
4. **R-04b-GPU/R-04c3**: 공간 준비 후 실제 모델·다노드 복구·독립 deadline/fence·권한·Credit까지 한 여정을 검증한다. 합성 event replay를 물리 수용 실적으로 계산하지 않는다.

FR-07/14/15/16/26/49/50/87·NFR-01/03·UR-02의 후속 수용 조건이며 원본268개 요구의 완료 상태는 변경하지 않는다.
