# pilot의 실제 runtime 구성과 O3 검증 범위

2026-10-02 KST, 검증 증분 v0.264, 제품 소스 `84ff284`/v0.263, 실제 제품 image v0.259/schema062다.
[증거](../evidence/release-pilot-authority-inventory-v0264-2026-10-02.json),
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md)를 함께 본다.

기존 설치를 반복하지 않고 P1-O3에 사용할 수 있는 클러스터 구성을 읽기 전용으로 조사했다. DRA v1 API는
있지만 현재 조회한 DeviceClass·ResourceSlice와 제품 namespace ResourceClaim은 모두0건이다. 기존 GPU Operator와
RuntimeClass metadata에서 적격 allocation/fence 원문을 확인하지 못했다. 이는 모든 외부 집행기의 부재를 증명하는
결론이 아니다. 노드의 실제 runtime 설정과 집행 동작은 아직 검사하지 않았다.

## 실제 조회와 신원

최종 조회는12:00:21~12:00:23 UTC다. 기존 owner-private kubeconfig를 FD로 고정하고 context/endpoint/CA,
cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 제품 namespace UID
`d663cd00-d4c0-4dec-8502-311aeafd33e9`, workstation1 UID/boot와 subject `user-25cp2`를 전후 대조했다.
노드 목록의 identity/boot와 선택한 상태도 두 조회에서 같았다. 전체 클러스터의 원자 snapshot은 아니다.
최종 실행은 metadata GET17회와 SelfSubjectReview2회이며 제품 객체 변경·DB 연결·노드 exec는0이다.

| 노드 | 아키텍처 | Ready / cordon | GPU 제품과 capacity / allocatable 광고 |
| --- | --- | --- | --- |
| workstation1 | amd64 | true / false | NVIDIA-TITAN-RTX, 1 / 1 |
| spark-6bd6 | arm64 | true / false | NVIDIA-GB10, 1 / 1 |
| workstation2 | amd64 | true / true | 해당 GPU 광고 없음 |

runtime은 모두 `containerd://2.2.3-k3s1`이다. workstation2는 이번 목록에서 확인한 cordoned 노드일 뿐,
시험 대상으로 추가하거나 uncordon하지 않았다. GPU 광고는 NVML·잔여 GPU·CUDA 성공이 아니며 H200을 필수로
요구하지 않는다. 기존 두 GPU 노드의 UID/boot는 이전 증거와 같다.

## runtime과 GPU 배포 metadata

RuntimeClass5개는 `crun`, `nvidia`, `nvidia-cdi`, `nvidia-experimental`, `nvidia-legacy`이며 각각 동명 handler와
scheduling 미지정을 반환했다. Kubernetes의 handler 문자열은 실제 host에 로드된 binary/config·우회 방지·독립
기한의 증거가 아니다. RuntimeClass를 새로 만들거나 변경하지 않았다.

DaemonSet은 clusterwide 목록에서 name/namespace에 nvidia/gpu/nri/dra/authority/fence가 포함되는10개를 선택했다.
gpu-operator9개와 kube-system의 MPS control1개이며 선택 규칙 밖의 이름·Deployment·정적 host process는 이 조사로
배제하지 않는다. GPU Operator image tag는 v26.3.2, toolkit v1.19.1, device-plugin v0.19.2다. device-plugin·toolkit·
feature-discovery·NFD·DCGM·validator6개는 desired/Ready2이고 driver·MIG·두 MPS4개는0/0이다. 이 숫자는
DaemonSet controller 상태이지 실제 driver/모델/GPU 반환 수용이 아니다. 선언된 image tag를 실행 digest로 확대하지 않는다.

ClusterPolicy의 devicePlugin.enabled=true, toolkit.enabled=true, cdi.enabled=true, cdi.default=false,
cdi.nriPluginEnabled=false를 확인했다. 별도 S1 NRI 관측기의 존재·부재나 fence 권한을 이 값으로 판정하지 않는다.
toolkit DaemonSet에 privileged 컨테이너·host-root와 containerd/CDI 관련 hostPath가 선언돼 있지만, 그 mount를
통한 config 읽기·socket 접근·새 집행은 이번에 하지 않았다. 기존 반입 helper의 승인을 포괄적 host 접근으로 확대하지 않는다.

## DRA discovery와 현재 객체

`resource.k8s.io/v1`은 DeviceClass, ResourceClaim, ResourceClaimTemplate, ResourceSlice와 claim status API를
광고한다. 이어 실제 clusterwide DeviceClass0·ResourceSlice0와 제품 namespace ResourceClaim0을 조회했다.
이는 해당 시점·scope의 목록 결과다. 다른 namespace claim·외부 driver process·실제 할당 이력을 전수 검사한 것이 아니다.
DRA API 존재만으로 활성 driver·할당 권한·launch-fence·deadline·물리 반환을 수용하지 않는다.

CRD는 이름/UID/group/kind만 추출했다. 선택 규칙의3개는 ClusterPolicy, NVIDIADriver, MachineDrainRule이며 마지막은
`dra` substring이 drain에 일치한 결과다. MachineDrainRule을 GPU DRA/반환 출처로 취급하지 않는다. CRD schema와
DaemonSet env/command·Secret 내용은 증거에 저장하거나 출력하지 않았다.

## 다음 실행 범위

P1-O2에서는 전용 archive PVC와 API-only CAS 설치가 이미 완료됐다. 현재 운영자 token은 이전 실제 조회에서 만료됐고
공개 JWKS 회전의 별도 승인 응답은 대기다. 이번 storage 승인으로 OIDC trust 변경까지 승인됐다고 해석하지 않는다.
승인된 현재 인증 확보 뒤 공식 CLI로 raw16 intent/verify·source witness·같은 PVC/API 재시작을 수행한다. endpoint가
같으므로 이를 위해 image rollout을 반복하지 않는다. 원래 Gap을 보존하고 이 보관 검증을 GPU 정산 권한으로 바꾸지 않는다.

P1-O3의 다음 조사 대상은 기존 두 GPU 노드의 실제 containerd/NRI/runtime handler 설정이다. 실행 전에 정확한 helper
Pod/controller UID·node/boot, 읽을 파일/socket·허용 field·비밀 제외 규칙·타 workload 영향을 고정한다. privileged helper
재사용이나 새 host-level observer의 영향은 기존 승인과 대조한다. 이 문서는 그 추가 접근이나 변경을 승인하지 않는다.
metadata만으로 전역 required plugin·CRI proxy·DRA advertiser 전환·GPU reset을 실행하지 않는다.

실제 profile이 확인되면 기존 allocation/release source·private transport·중앙 reviewer/challenge/attest/decide와
usage/release·원장·Credit으로 연결한다. 이미 구현된 relay/회계기를 다시 만들지 않는다. 자체 서명 JSON, API404,
Pod 종료·관측 누락은 독립 fence나 물리 반환 증거가 아니다. 동일 사용자 LWS의 누락 source·철회·응답 유실·재시작·
재실행 우회와 비영 정산을 수용한 뒤 지원 GPU·같은 설치 P2·P3·고정 RC 전수 회귀로 진행한다.

## 검증 결과와 보존

초기2회는 CRD 전체 목록 처리에서 `PilotReadOnlyRequestFailed`로 종료했다. 기존 helper의 제한은 응답4MiB/15초/
nonzero를 같은 코드로 처리하므로 실제 원인을 크기·권한·클러스터 장애 중 하나로 확정하지 않는다. CRD를 metadata
출력으로 축소한 중간 실행1회와 DRA 객체 조회를 포함한 최종 실행1회가 exit0이었다. 불완전 조회를 성공으로 합산하지 않는다.

이번 제품/시험 소스 변경0·신규 시험0·pytest 수집/실행/통과0이다. 직전 관련156/156과 전체5,792 수집만은 v0.263의
기록이며 재실행하지 않았다. 실제 inventory2회도 pytest 통과 수에 넣지 않는다. 문서·증거 JSON·private proof hash·
원본11·동결45·SQL/lock63·diff 검사의 최종 결과는 연결된 증거를 따른다.

Secret·OIDC·Deployment/PVC·RBAC·host/runtime/GPU·source/key/outbox·원문·Unknown 예약/Credit/slot 변경0이다.
보존35DB를 시작/migrate하지 않았고 새 PostgreSQL/API/tunnel도 시작하지 않았다. 제품 Ready·API 인증·DB 원장·
source head는 이번에 재조회하지 않았으므로 이전 값을 새 사실로 쓰지 않는다. 첫 배포판은 미완료다.
