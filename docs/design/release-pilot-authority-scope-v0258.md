# pilot의 현재 GPU 광고와 authority 수용 범위

2026-10-02 KST, 기준 `757ebe3`, 검증 증분 v0.258이다. 제품 소스 v0.257/schema062와 마지막 실제 반입
image v0.254를 구분한다. [현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[증거](../evidence/release-pilot-authority-scope-v0258-2026-10-02.json)를 함께 본다.

현재 Rancher pilot의 두 노드는 Ready이며 각각 GPU1을 광고한다. 지정8개 자기 권한 리뷰도 허용됐다.
과거 H200 service account의 부족한 권한을 이 pilot의 현재 장애로 반복하지 않는다. 다만 GPU 광고·RBAC 허용은
실제 CUDA 실행, 독립 allocation/fence/반환 출처, 새로운 host 변경 승인이나 첫 배포판 수용이 아니다.

## 실제 조회와 증거 한계

06:22:02 UTC의 metadata 조회, 06:22:58 UTC의 metadata/권한 조회와 06:28:19 UTC의 재검사를 기록한다.
각 실행에서 기존 공식 target probe를 전후 실행하고 kubeconfig FD/context·cluster/system/trial namespace UID와
workstation1 UID/boot를 고정했다. subject는 `user-25cp2`이며 노드 metadata는 실행 안의 두 조회에서 같았다.
두 권한 실행의 결과도 timestamp를 제외하면 같다. 이는 시점별 일치이지 클러스터 전체의 원자 snapshot이 아니다.

| 노드 | 아키텍처 | GPU 제품 label | capacity / allocatable 광고 | Ready / cordon |
| --- | --- | --- | --- | --- |
| workstation1 | amd64 | NVIDIA-TITAN-RTX | 1 / 1 | true / false |
| spark-6bd6 | arm64 | NVIDIA-GB10 | 1 / 1 | true / false |

두 노드 모두 runtime은 `containerd://2.2.3-k3s1`이고 Disk/Memory/PIDPressure는 False다. GPU 제품은 node label이며
NVML 실측이 아니다. allocatable은 다른 Pod의 점유를 뺀 잔여량이 아니다. 실제 GPU 점유·driver 건강·CUDA 실행·
엔진 호환성·통신 성능·host socket/checkpoint·집행 정책을 조회하거나 검증하지 않았다.

현재 `cluster-policy`의 devicePlugin.enabled=true, cdi.enabled=true, cdi.default=false,
cdi.nriPluginEnabled=false를 읽었다. 이 플래그는 별도로 등록한 NRI observer의 부재나 독립 fence의 존재를
증명하지 않는다. Operator·CDI·DRA·kubelet/CRI 설정을 변경하지 않았다.

지정 권한은 cluster의 nodes get/list와 고정 system namespace의 pods create, deployments.apps create/patch,
secrets patch, persistentvolumeclaims create, daemonsets.apps create다. 모두 `kubectl auth can-i --quiet` exit0이다.
SelfSubjectReview/AccessReview만 POST하며 제품 객체 create/patch는0이다. 사용자 이름만으로 Rancher의 역할 이름을
확정하지 않는다. resourceNames·개별 객체의 admission·PSA·CAS·현재 제품 내부 심사 권한은 이 리뷰로 수용하지 않는다.

## O3 구현과 실제 authority의 구분

[allocation provider](serving-o3-allocation-authority-provider.md),
[private transport](serving-o3-private-authority-transport.md),
[authority relay 수용 실행기](serving-o3-authority-relay-acceptance.md)는 이미 로컬 구현돼 있다.
이번에 별도 회계기·queue·provider를 다시 만들지 않았다. 실행기는 두 노드의 allocation2와 노드별 launch-fence,
independent-deadline, physical-release6, 총8개 source의 scope·독립 신원·custody·raw/head/ACK·재개를 검사한다.
8개는 기존 source 계약이지8명 운영자나8개 노드를 요구하는 조건이 아니다.

그러나 key와 source ID를 나누거나 자체 JSON에 서명하는 것만으로 실제 독립성이 성립하지 않는다.
실제 producer가 어떤 allocation을 언제 부여/끝냈는지, controller/container의 재실행을 무엇이 차단하는지,
독립 기한과 모든 generation의 실제 반환을 어떻게 확인하는지 증거가 필요하다. transport receipt의 권한 flag는
계속 false다. 같은 사용자 LWS 실행의 적격 원문을 기존 중앙 current reviewer·challenge/attest/decide와 원자
usage/release·원장·Credit으로 연결해야 비영 정산 수용이 된다.

[과거 설치 영향 검토](allocation-source-install-review.md)의 S1 관측 canary는 이후 실제 수용 이력이 있다.
당시의 S1 미실행 판정을 현재로 반복하지 않는다. 반면 S3 runtime hook/CRI/DRA 집행 profile의 실제 독립 출처와
우회·기한·반환 수용은 남는다. 현재 source-side 집행 설정을 이번에 검사하지 않았으므로 외부 구성요소가 없다고
단정하지 않는다. 과거 v0.247 source0도 이번 중앙 DB/API 재조회 값이 아니다.

## 다음 필수 개발과 시험

1. 승인된 exact 제품 대상에서 공식 [자격 복구 운영자](release-pilot-credential-operator-v0252.md)와
   [TLS/역할 검사](release-pilot-credential-checks-v0253.md)로 DB5역할·API CA/키·cursor·전체 client trust/custody를
   복구한다. 제품4개 정지/Pod0·DB 세션 회수/부재·Secret CAS·새 trust·제품 복귀와 옛 자격 거절을 실제 검증한다.
   이 변경 승인 응답은 아직 없다. 기술적 Secret patch 권한과 승인된 임시 Secret 생성은 이 회전 승인과 다르다.
2. 최신 Client 보정까지 포함한 source/wheel/image를 대조하고 exact manifest/CAS rollout을 수행한다.
   [이미 반입한 image](release-pilot-relay-image-v0256.md)는 amd64/v0.254이고 v0.257 Client 보정이 없다.
   기존 image를 arm64에서 실행 가능하다고 표시하지 않는다. 양 노드 GPU 시험 전에 실제 지원 아키텍처별
   image·엔진·GPU·모델·자원·통신 경로를 고정하고 검증한다. H200만을 필수로 요구하지 않는다.
3. 별도 승인된 [영속 archive](release-pilot-archive-storage-v0248.md)의 Longhorn1GiB PVC·Secret/API 변경을
   현재 UID/owner/CAS로 적용하고 same-store API 재시작·raw witness·실제 node-side ACK/재개·전체 사용자 현재성을 수용한다.
4. O3 source-side profile의 정확한 target·집행/관측 주체·runtime/host diff·권한·타 workload 영향·원복을 준비해
   기존 pilot 승인과 대조한다. 전역 required plugin·CRI 변경·DRA advertiser 전환·GPU reset은 자동 승인 범위가 아니다.
   누락 source·철회·응답 유실·재시작·재실행 우회에서 Unknown을 보존하고, 같은 실행의 비영 원장/Credit을 수용한다.
5. 지원 GPU의 두 rank 실제 결과와 장애/drain/정산, 같은 설치의 공식 P2 사용자 여정, P3 배포/복구와
   고정 RC 전체 회귀를 완료한다. 완료한 image 반입이나 CPU smoke를 다음 GPU/authority 성공으로 대체하지 않는다.

## 시험과 보존

이번 제품/시험 소스 변경0·신규 시험0·pytest 수집/실행0이다. 실제 조회3개는 pytest 통과 수에 합산하지 않는다.
v0.257의 관련60/60과 전체5,664 수집만은 이전 실행 기록이며 이번 재실행이 아니다. 문서 링크·JSON/raw hash·
원본11·동결45·SQL/lock63와 diff를 검증한다. 최종 결과는 연결된 증거를 따른다.

이번 Secret·실제 제품 DB·GPU 실행·host/Operator 설정·source 등록·제품 rollout·Unknown 해제0이다.
보존35DB를 시작하거나 migrate하지 않았으며 보호 source/key/노드 original outbox를 변경하지 않았다.
제품 v0.244는 과거 마지막 GET 이력이지 이번 제품 건강 확인이 아니다. 이번 metadata 조회로 P1/P2/P3를
완료로 바꾸지 않으며 첫 배포판은 미완료다.
