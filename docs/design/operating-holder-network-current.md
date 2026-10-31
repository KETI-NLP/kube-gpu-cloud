# 실제 holder의 CNI 상태와 현재 API egress 연결

기준 `222aa192` / v0.829 후속 / schema066.
[검증](../evidence/operating-holder-network-current-2026-10-31.json).
이번에는 실제 원래 holder2/호출자/전송/예약 전 capacity를 연결했고, 두 초기 실행 프레임의
**통신 실패 원인과 수정 후 실제 TLS 도달성**을 확인했다. Go activation·GPU 사용자 실행·
LWS·중앙 예약/정산이나 첫 배포판 수용은 아니다.

## 실제 진행과 실패 지점

현재 cluster/node/helper/boot·pilot·승인된 quota·Draft/placement를 GET-only 대조했다.
기존933/ceaac 설치/FIRST/cache/mount와 W1 기존/Spark 새 검증 관측 이미지는 그대로 재사용했다.
원래 server-normalized holder 계획2개를 실제 CREATE했고 응답 UID를 같은 호출자 메모리에 보존했다.
Spark UID는 `70114c06-e22b-49f1-9794-7c8b70d0b02b`,
W1 UID는 `e4efe78a-ace3-4103-924e-3329af28b385`다.
CAP13/고정 mount/Memory256Mi/같은 node·RuntimeClass 범위를 유지했다.

첫 transport constructor는 operator 출력이 backup 아래라 기존 private `/tmp` 정책으로 거절됐다.
첫 child·packet·native 효과 전이었으므로 같은 호출자/원래 CREATE 응답을 유지하고 새 private /tmp만 사용했다.
다음 `current()`는 CREATE 뒤 Calico가 추가한 정상 annotation3개 때문에 거절됐다.
이때도 child/Popen/pipe 전송은0이었다. 실패한 미사용 adapter는 별도 보존했다.
보정한 모듈로 같은 CREATE 응답의 **아직 미기동 adapter만** 구성했고, 옛 native FD/owner를 채택하지 않았다.

수정 후 두 Running holder의 현재 UID/spec/image/RuntimeClass·같은 원래 transport capacity·
ScheduledObserverFactory preflight가 실제로 통과했다. observer의 자기 SA API 목적지는
Rancher 관리자 proxy가 아닌 기존 직접 Kubernetes service/CA로 명시했다.
source registration/session/publisher의 실제 생성은 하지 않았다.

같은 부모의 원래 exec/Popen2와 `FirstPilotDriver`로 단기 executor 자격600초와
기존 승인된 private Memory stage를 사용해 pair packet2를 실제 전송했다.
한쪽 ready를 기다린 뒤 다른 쪽을 보내지 않았다. 이후 두 원래 Popen은 모두 **실제 exit1**이었다.
원래 stderr는 `OriginalGPUNodeBootstrap.current()`의 첫 Kubernetes 신원 확인 연결 timeout을 보였다.
실패는 `runtime_gpu_host_environment.enter()`의 namespace 진입 전 점검 안에서 발생했다.
BootstrapRetained/S1 준비/Go child/activation·GPU·LWS·중앙 admission은 수용되지 않았다.
관찰 timeout을 종료라고 추정한 것이 아니라 같은 원래 자식들의 terminal exit를 확인했다.

## CNI annotation 수용 계약

현재 CNI image는 `rancher/hardened-calico:v3.32.0-build20260511`과
`rancher/hardened-flannel:v0.28.4-build20260511`이다.
Calico의 `containerID`, `podIP`, `podIPs`는 CNI가 Pod에 기록하는 상태 필드다.
정의와 IP/ID patch 동작은 [v3.32.0 상수](https://raw.githubusercontent.com/projectcalico/calico/v3.32.0/libcalico-go/lib/backend/k8s/conversion/constants.go)와
[v3.32.0 CNI 상태 갱신](https://raw.githubusercontent.com/projectcalico/calico/v3.32.0/libcalico-go/lib/backend/k8s/resources/workloadendpoint.go)을 대조했다.

`runtime_installer_transport.holder_metadata`는 label과 기존 선언 annotation을 정확히 보존한다.
추가 허용은 `cni.projectcalico.org/`의 위 상태3개뿐이며 wildcard·IP pool 등 CNI 입력은 허용하지 않는다.
완전한3필드·64자리 hex ID·최대2개 단일 host CIDR·주소 family 중복 부재·현재 PodStatus IP와
순서/값 일치를 확인한다. 첫 완전한 Running/Ready snapshot을 같은 transport 메모리에 고정하고
이후 삭제/변조·접근 심사 중 경합을 거절한다. CREATE 응답을 현재 metadata로 고쳐 쓰지 않는다.
이 상태는 sandbox/native owner·source 신원·allocation/fence/반환 권위가 아니다.
Pod UID·전체 spec·image·restart0·현재 권한/RuntimeClass·원래 Popen/FD 검사는 그대로다.

## egress 원인과 최소 수정

system namespace의 기존3정책은 유지됐다. default-deny와 옛 holder별 정책2개 중
후자는 옛 `source-install-session` label과 옛 API IP에 연결돼 있었다.
현재 holder는 새 verification label이고, source 파일의 현재 제품 API service는 다른 IP다.
따라서 새 holder의 bootstrap proxy443 경로가 열려 있지 않았다. 더 높은 kubeconfig/새 RBAC·
driver 교체나 GPU reset이 필요한 실패가 아니었다.

`scripts/runtime_installer_egress.py`는 신뢰된 installer가 독립적으로 확인한
현재 Service/Endpoint·원래 holder UID·namespace UID에서 exact NetworkPolicy를 순수 렌더링한다.
쓰기/탐색/권한 제공자는 없고, 최대16개 unicast address/TCP port·단일 정확한 verification label만 쓴다.
hostname·범위 CIDR/전체 subnet·loopback/link-local/multicast/unspecified·중복/잘못된 port·
삭제 중 holder·`default`/`kube-*` namespace·잘못된 UID는 거절한다.
default-deny나 옛 정책을 변경하거나 옛 source epoch의 selector를 복사하지 않는다.

실제로 원래 제품 API Service UID·clusterIP·EndpointSlice UID/ready·정확한 API Pod UID/IP·
native Kubernetes service/endpoint와 기존 선언 CA/목적지를 대조했다.
Service의 named targetPort도 현재 Pod의 `https:8443`와 EndpointSlice의 숫자 port로 확인했다.
현재 필요한 TCP 목적지는 다음5쌍이었다.

- Rancher `10.1.92.12:443`
- Kubernetes service `10.43.0.1:443`와 현재 backend `10.1.92.12:6443`
- 제품 API service `10.43.144.129:8443`와 현재 API Pod `10.42.2.106:8443`

같은 두 holder의 label/UID만 대상으로 server dry-run2회 후 내구 intent·현재 권한 확인·
정책 CREATE2회를 수행했다. CIDR는 단일 `/32`이며 ingress/host network·RBAC는 열지 않았다.
그 뒤 **같은 holder 각각에서 논리 peer3개 모두 TCP/TLS·CA·hostname 검증이 통과**했다.
source CA와 원래 private stage의 CA만 읽었으며 token을 읽거나 보내지 않았다.
이는 통신 경로 수정 수용이다. 원래 실패 packet 재전송·native/Go/GPU 재시작이나
실제 bootstrap 안의 다음 권한/자원/물리 증거 검사를 대신한 것이 아니다.

## 시험·정리·보존

최종27전체파일은 같은4,660 소스 SHA에서 소스/별도 기존933 설치 환경 각각
**882수집/882실행/882통과**, JUnit 사례 일치·실패/오류/skip/잔여TMP PG0·합산0이다.
새50은 CNI 현재성25·egress 정확한 목적지/selector/입력 거절25다.
전체 **33,642는 수집만/전수0**, 기존33,592 ID 보존이다.
Ruff/format4·원래 package map의 scoped mypy2·diff 검사를 통과했다.
예비94중93통과/1실패는 공유 TEST fixture에 새 label을 기본 추가한 부정합이었다.
기존 기본값을 보존하고 새 사례만 명시해94통과했다. CNI 단계의 별도26파일 각857과
egress 예비25 및 초기33,617 수집은 최종 수에 가산하지 않는다.

원래 자식2의 exit1을 확인한 뒤 local pipe만 닫았다. 거절된 native close/복구를 호출하거나
정상 S1 종료/원복 receipt를 만든 적은 없다. 자기 holder2와 새 정책2만 원래 UID/RV 조건으로
DELETE·부재 확인했다. 원래3정책의 UID/spec·최소 quota/used0·기존 pilot·중앙 Draft rev1/미예약은 같다.
원래 helper를 통한 metadata-only readback에서 두 자기 Pod UID의 kubelet 디렉터리와 mount 부재,
남은 underlying stage의 빈 상태·해당 초기 host journal 부재를 확인했다.
이 부재는 초기 실패 trace의 보조 증거이지 GPU 반환/fence/정산 권위가 아니다.

source/key/epoch/서명 원문·DB/PVC·Unknown/Credit·보존35DB·SQL001..066/uv.lock·원본11/동결45는 유지다.
이미지 재빌드/import·host prefix 재설치·driver/reset/reboot/Rancher 이동·Go 시험0이다.
audit291과 직전198/이전184·288·781 SHA를 대조했다.
자격·키·node Memory stage·private packet·원문/DB는 복사/커밋하지 않고,
검증/실패/terminal/own-UID transcript만 비공개 backup에 보존했다.

## 다음 필수 개발·시험

P1-O3/R2: 완료한933 설치/FIRST/cache/mount/quota/관측 이미지 수용은 반복하지 않는다.
종료한 원래 child/packet은 재사용·재전송하지 않는다. 보정한 CNI 검사와 현재 endpoint 정책을
적용한 **새 명시적 installer 시도**를 준비하고 current 권한/source/pin/공간·단기 자격을 재검사한다.
source/key/session·중앙 회계는 유지하고, 새 pre-CID installer attempt와 실제 CREATE UID로
같은 원래 부모/installer/Go child/live FD를 끝까지 유지한다. bootstrap·actual member·
GPU/LWS/사용자 TLS·독립 allocation/반환·raw/headACK/current·유실/재전송/재시작·
기존 중앙 비영 원자 정산·지원 다중노드가 여전히 필수다.
그 뒤 동일P2 공식 사용자 여정 → P3 배포/장애/복구/RC·고정 소스 전수다.
첫 배포판 미완료·physical_backing_verified=false다.
