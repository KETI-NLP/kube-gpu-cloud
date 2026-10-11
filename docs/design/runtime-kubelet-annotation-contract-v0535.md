# 실제 kubelet·CNI 주석의 닫힌 비교 계약

## 실제 발견과 근거 수준

P1-O3 독립 runtime 입력 준비 중, 기존 API Pod의 **알려진 UID**를 Kubernetes GET와 primary containerd의 typed ListPodSandbox/PodSandboxStatus로 읽었다. 양 노드 kubelet configz·기존 승인 RO helper의 AMD prefix payload695/hash·GPU mapping1·CDI3·실제 파일/디렉터리 pin도 읽었다. 사용자 LWS 실행·새 할당·native 권위·물리 반환 시험이 아니다. 개발535를 host532에 설치하지 않았다.

같은 기존 API Pod의 runtime annotations에는 `kubernetes.io/config.seen`과 `kubernetes.io/config.source=api`가 있고 API에는 없다. 반대로 API에는 `cni.projectcalico.org/containerID`, `cni.projectcalico.org/podIP`, `cni.projectcalico.org/podIPs`가 있으나 해당 첫 sandbox config에는 없다. 그 외 주석은 일치한다. 사용자 Pod에 API Pod의 UID/cgroup/자원/security/program을 복사하지 않는다.

기존 deferred Run은 전체 runtime opaque와 API annotations를 정확히 비교했다. 미래 kubelet-local timestamp를 독립 승인 bytes에 미리 넣을 수 없으며, Run 후 CNI 결과가 API에 추가되면 Create의 동일 Run/program 재검사도 충돌한다. 이것은 실제 기존 Pod 데이터에서 발견한 계약 불일치다. 실제 사용자 first Run 실패를 이번에 실행했다고 주장하지 않는다.

Kubernetes의 source/first-seen 보존 처리는 [공식 v1.35.5 소스](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/pkg/kubelet/config/config.go)를 확인했다. 저장된 같은 버전의 `kuberuntime/labels.go`는 Pod annotations의 Run 전달과 별도 Container annotations 작성을 구분한다. 버전 문자열·upstream 코드는 설치된 RKE2 ELF의 권위 증명이 아니다. CNI의 실제 network 입력 사용은 [Calico 공식 소스](https://raw.githubusercontent.com/projectcalico/calico/master/cni-plugin/pkg/k8s/k8s.go)를 참고하되 master와 설치 binary를 동일시하지 않는다. 세 결과 키의 실제 차이는 private 원문으로 별도 고정한다.

## 선택 가능한 닫힌 계약

`rpc.kubelet_annotations = {"profile": "gpu-platform-kubelet-api-local-annotations/v1"}`를 독립 설치 선언에 명시한 **API-origin fresh deferred Run/Create + 기존 original CRI custody**만 지원한다. legacy/no-marker 경로는 기존 전체 일치 그대로다. 새로운 source/중앙 권한/API/CLI/journal/회계기는 없다.

| 비교 대상 | 처리 | 거절/보존 경계 |
| --- | --- | --- |
| incoming Run 진단2 | 파생 opaque/API 비교 사본에서만 제거 | 둘 모두 필요·source exact `api`·유효 RFC3339 0..9 소수/UTC 또는 offset. 시각은 currentness·lease·fence 증거가 아님 |
| 독립 승인 opaque | 진단2·CNI 결과3을 포함하지 않음 | empty/default여도 거절·incoming으로 정책 승인0 |
| current API annotations | 위 결과3만 비교 사본에서 제외 | API에 진단2 삽입 시 거절·전체 Pod snapshot의 결과3은 그대로 보존 |
| incoming Run CNI 결과3 | 제거하지 않음 | 첫 Run에 있으면 거절·이 profile로 재생성/재실행 지원을 추정0 |
| 나머지 annotations/runtime 값 | exact 비교 | prefix/wildcard0·ipAddrs/ipv4pools/network 입력·일반주석·DNS/hostpath/security/device/resources 그대로 |
| Create config annotations | 기존 exact opaque 그대로 | Pod 진단 키를 Container annotations로 일반화하지 않음·saved Run sandbox_config는 원래 bytes와 동일 |

wire는 동결 descriptor/원래 canonical parser로 검증한다. 함수 `runtime_kubelet_annotations.residue`는 비교 residue만 반환한다. 받은 first raw·canonical 실제 request·saved sandbox config·S1 hash/event/response·Unknown 판단은 바꾸지 않는다. 임의 API 결과 값으로 CID/IP/networknamespace/device/native 권위를 만들지 않는다. 기존 CNI lease/실제 netns FD·최종 OCI·device/image·original kernel peer·중앙 member/graph/권한/current 검사는 그대로다.

미해석 `runtime_member_resolution`과 bound execution의 공통 `_rpc_inputs`에서 닫힌 정책·독립 opaque를 중앙 조회나 host I/O 전에 검사한다. deferred materialization→실제 RPC 직전→Create program 재검사에 같은 정책을 전달한다.
`OriginalSandboxRPC`는 original captured received Run 없이는 marker를 받지 않는다. 같은 capture의 원래 frame이 deferred Run/Create인지, frame 선언의 marker가 같은지, 같은 독립 opaque/member 검사에 통과하는지 재검사하고 canonical 정책 bytes를 기존 immutable `_policy`에 고정한다. 다른 execution/capture/정책·full-request legacy를 빌려 marker를 적용하지 못한다.
`pod_view`는 수정하지 않았다. 진단2/결과3을 포함한 full metadata/spec이 검사 전후 바뀌면 효과 전 거절한다. annotation 비교를 통과해도 실제 실행 권한이나 current grant가 생기지 않는다.

## 최종 시험·보존

관련14파일 693 수집/실행/통과·신규80(새 파일76/기존 RPC4)·fail/error/skip0·경고2다. `693 passed, 2 warnings in 556.62s (0:09:16)`. 전체554파일 15,415 수집만/전수 실행0·같은 source1485·고유 case·collection/JUnit exact다. 집중76/초기59·97/중단84는 중복 합산0이다.
순수 규칙·malformed/foreign/source/API injection/wildcard 거절·실제 컴파일 program·legacy·중앙 조회 전 거절·same original capture 정책 고정·32 authenticated 경쟁·재시작/replay·raw/S1/Unknown 응답 유실·전체 Pod race를 검증했다. local Go/Unix/pidfd/S1은 실제이나 positive central/native/Pod ports는 TEST다.
Ruff/format6파일·mypy4제품·설계/OpenAPI/CRI descriptor/diff 검사 통과다. 초기 tuple/list assertion/Start 단계 누락2·잘못된 시험 loop4를 보정하고 검토 보강 전 회귀는 SIGINT로 정상 fixture 정리·exit2 기록 후 최종 소스로 재실행했다. 제품 권한/kernel/native/current guard 완화0이다.
기존 source1483 중 제품3/test1 변경·다른1479/native70·SQL/lock63·원본11/frozen45/history·직전 private46+42+343 보존·자체 /tmp PostgreSQL 잔존0이다.
실제 제품4 UID/spec/Ready1·API/DB Pod/Secret hash·node UID/boot/helper·Draft1/placement1/Ready scope5/policy2/Credit 전후 보존·같은 기존 read token2 재사용/새 발급0이다. 공식 CLI temporary credential 파일만 API Pod private tmp에서 사용·정리하며 durable Secret 수정0이다.
host RO helper exec는 실제다. host write/새 cluster resource/source CAS/새 group/예약/GPU/first native·kubelet 신호/device BPF·수동 DB/보존35DB/old pilot 접촉0이다. 설치 image523/AMD host532·마지막 source7과 미설치 개발535를 구분한다.

## 실제 읽기 실패도 보존

처음 nodes/proxy access helper 인자 누락은 configz/host exec 전에 거절됐다. 이어 기존 crictl pods 두 번은 sandbox status NotFound로 실패했다. CLI가 stale 항목을 조회했을 가능성은 있으나 원인 확정·알려진 Pod의 부재/물리 반환 추정0이다.
첫 direct-gRPC 시도는 shell quoting으로 SyntaxError·실행0이었다. 인라인 Python을 보정한 새 시도에서 실제 API UID label selector와 같은 sandbox ID의 typed Status만 읽어 성공했다. 이전 실패 로그·configz 원문은 덮어쓰지 않는다. 코드/비밀 원문은 public evidence에 넣지 않는다.

## 미완료·다음 개발과 시험

새 prefix의 native/state/netns 디렉터리가 아직 없다는 실제 읽기를 보존했다. 미래 inode/PID/Pod UID/request/receipt를 작성하지 않았다. 원래 승인 RW parent 범위의 explicit private layout 준비 후 실제 pin을 얻는 작업, 나머지 독립 opaque/native·actual group/Pod selector·원래 manager FD 유지/조건부 복구가 필요하다.
새 marker는 installed host532에 없는 계약이다. 입력 전체를 준비한 뒤 원래 공식 offline 공급으로 필요한 변경을 **한 coherent 설치**에 묶고 기존 source의 current CAS와 연결해야 한다. encoder만을 위한 rollout 반복은 하지 않는다.
다음 P1-O3는 한 retained owner의 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 usage/release/원장/Credit 비영 정산/멀티노드다. 이어 같은 P2 공식 설치·사용자·복구→P3 운영/RC/최종 전수 실행이다. static 준비 없는 Unknown·일회성 SELF probe·Unknown/Credit/slot 강제 해제·동일 승인 재질의0이다.
