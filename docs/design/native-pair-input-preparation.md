# 현재 실행 선언을 원래 SSH pair에 연결하기

## 2026-11-18 실제 멤버의 컨트롤러 메타데이터와 노드 제어

실제 LWS의 두 관측 경로가 준비된 뒤 Spark의 첫 bind가 Pod sandbox 설정 검사에서 거절됐다.
설치본의 오류 위치를 배포한 wheel과 대조했다. 실제 Pod에는 LWS의 size·leader-name과
Volcano의 scheduling group 메타데이터가 있었고, 새 템플릿은 이를 처리하는 기존 프로필을
선택하지 않았다. 중앙 승인 manifest 해시, 실제 두 Pod, 원래 템플릿을 대조해 같은 거절을 재현했다.
새 템플릿이 기존 프로필을 지정하면 양 rank의 sandbox와 Create 설정이 로컬에서 검증된다.
기존 프로필은 같은 실행 ID, rank, Pod 이름과 컨트롤러가 생성한 값을 대조한다.
[실제 실행 및 재현](../evidence/native-member-bind-2026-11-18.json)

배치·Pod 상태·원문 등록·정산 요청은 Kubernetes와 플랫폼 API의 제어 범위다.
현재 SSH 실행기는 노드 관리자의 권한으로 kubelet의 CRI 연결을 전환·복원하고,
원래 실행 프로세스와 FD를 유지한다. GPU 접근 회수와 반환에 필요한 cgroup·장치 상태도 노드에서 확인한다.
이 호스트 작업에 사용자별 SSH·sudo 입력이 필요한 상태는 개발 검증 경로에만 해당한다.

제품의 일반 실행 흐름은 API 요청에서 시작해 설치된 노드 실행 주체로 내부 제어를 전달해야 한다.
호스트 권한은 설치 단계에서 한 번 구성한다. 기존 실행이 kubelet을 전환하는 동안에도
같은 실행의 원래 프로세스와 종료 결과를 유지할 수 있어야 한다. 정상 예약·실행·반환에서
사용자 터미널 입력이 없어야 제품 인수 조건을 충족한다.

## 2026-11-18 관측 계정의 예약 전 확인과 종료 관측

새 시도 `645f49b5`에서 두 S1, 같은 LWS `54356dbd`의 두 Pod 배치, 노드별 source 등록을 확인했다.
첫 Kubernetes 관측기 객체를 계획하는 단계에서 두 노드의 고정 ServiceAccount 이름이 점유돼 있었다.
현재 source의 읽기 전용 응답과 두 새 수명 저널에서 Kubernetes 생성 요청이 없었음을 대조했다.
기존 계정의 원래 Pod·ClusterRoleBinding과 UID는 11월 8일 관측기 저널에 일치했다.
두 예전 소켓 coordinator의 원래 복구 영수증과 종료 로그를 보존했다.
승인된 객체 14개와 원래 Job이 소유한 종료 Pod 2개는 해당 UID로 정리했다.
이번 S1 두 개에는 공식 실행 차단과 immutable을 적용했다. 두 노드 4KiB CUDA 서명 기록
`0b77d4cd`와 독립 결정 `2b537e48`로 사고 `c9204add`의 예약·Credit 보류가 해제됐다.

`ScheduledObserverFactory.preflight`는 기존 HTTPS와 대상의 UID 검사를 거친 뒤 각 노드의 고정 계정을
정확한 이름으로 조회한다. 현재 객체가 있으면 `ObserverServiceAccountConflict`와 노드 UID를 보고한다.
`--check`, bootstrap, 예약의 preflight에 모두 적용된다. 이후에는 기존 생성 직전 inventory 검사가
경합이나 다른 객체의 상태 변화를 검사한다.

예전 관측기는 별도 시스템 namespace에 있고 그 실행 구역은 사라졌다. 기존 UID를 사용하는
`ObserveSession`에서도 정리 전용 target 대조를 사용한다. 양쪽 target snapshot과 원래 Pod UID,
현재 GET·로그 권한, 원래 coordinator의 복구 로그를 검사한 뒤 종료 기록을 수명 저널에 남긴다.
생성 및 live Ready는 현재 실행 구역을 계속 요구한다.

운영자 SSH는 kubelet을 교체하는 동안 원래 노드 프로세스와 통신하는 개발 검증 경로다.
호스트 sudo 인증과 중앙 Kubernetes 제어는 각각 필요하다. 메뉴의 `start`는 두 sudo 인증 후
bootstrap을 한 번 보내고, 같은 세션의 S1을 읽어 두 노드가 확인됐을 때만 예약한다.
셋업과 예약을 한 번만 호출하고, 명시적 대기 결과에 한해 기존 조회와 준비를 정해진 횟수만 진행한다.
제품 정상 경로는 설치 때 승인된 제한된 노드 실행 주체로 해당 호스트 작업을
호출하고, 중앙에서 같은 실행 ID의 관측과 종료를 이어 갈 수 있어야 한다.
[실행과 검증](../evidence/native-observer-name-conflict-2026-11-18.json)

## 2026-11-18 공식 사고 복구와 원래 세션의 종료 제어

사고 `765a42e9`의 원래 S1 두 파일은 운영자 별도 읽기와 기존 helper에서 노드별 6개 파일 전체가 일치했다.
정확한 두 원본 쓰기 차단 뒤 원래 바이트와 실제 read lease·immutable·쓰기 EPERM을 확인했다.
양쪽 기존 source의 4KiB 자기 CUDA context 검증은 각 4개의 서명 기록으로 중앙에 보존됐다.
고정 catalog 연결에서 사고 namespace만 403이라, 기존 공식 renderer로 그 이름의 실효 GET을 추가했다.
이후 별도 개발 관리자 계정에서 현재 계획과 원문을 대조했고, 결정 `1b0f690d`가 해당 예약과 보류를 원자 처리했다.
사고의 재실행 차단과 미측정 이력은 유지된다. [실제 복구](../evidence/incident-765a42e9-originals-2026-11-18.json)

새 Draft `ea38a3ea`와 배치 `997571b5`는 여전히 유효한 구역과 기존 세 정책의 UID·현재 spec을 대조해 준비했다.
배치 승인 응답을 읽어 운영자 사전 검사까지 수용했다. 기존 사고·예약을 새 시도 입력으로 넘기지 않는다.

운영자 터미널의 `operating`은 JSON 객체 `node_uid`와 `request`를 받는다. `request`는 기존 v4 요청 계약을
사용한다. 두 원래 frontend가 기동한 뒤에만 정확한 한 노드의 같은 SSH port로 전달한다. `observe-operating`은
`node_uid`만 받아 그 port의 미확정 원래 응답을 읽는다. 요청 전송은 반복하지 않는다. 요청과 검증된 응답은
기존 비공개 증거 디렉터리에 남고, 터미널에는 응답 해시를 표시한다.
관련 로컬 회귀 212개가 통과했다. 과대 입력, 원래 다른 노드, frontend 시작 전, 지연 응답의 재전송을 거절했다.
새 배치의 같은 LWS 사용자 GPU 실행과 정상 반환·비영 정산은 실제 검증 대상으로 남아 있다.

## 2026-11-18 사고 765a42e9 원래 SSH 기록 보존

원래 SSH wrapper는 각 응답을 원격 파일에 fsync한 뒤 운영자에게 보낸다. 두 원래 디렉터리의 inode, 응답 인벤토리 해시와
wrapper 종료 기록을 대조했다. 실제 bootstrap과 종료 원문은 당시 운영자 해시와 일치한다. 파일 전체를 읽은 S1은
노드별 12,288바이트이며, 중앙 복구 계약의 읽기 전용 파서가 원래 header와 빈 event 테이블을 확인했다.
현재 GPU UUID·PCI·드라이버를 읽어 같은 boot의 등록 장치와 대조했다.

원래 종료 응답과 wrapper의 exit0을 기존 typed 참조에 담아 공식 API가 `99a39cd2`를 보존했다. 중앙의 참조 보존과
호스트 원문 읽기는 서로 다른 증거다. 호스트의 양성 쓰기 차단·장치 검증과 독립 결정은 아직 필요하다.
자동 승인 검토가 원래 S1 두 파일의 영구 차단 표식과 immutable 설정을 거절해 적용하지 않았다.
기존 시도 retirement·두 노드 격리와 해당 `Unknown` 보류는 유지한다.
[실제 원문 검증과 공식 참조](../evidence/incident-765a42e9-originals-2026-11-18.json)

## 2026-11-18 실제 S1 이후 멤버 조회와 중지 복구

같은 운영자 TTY에서 `Draft1`의 미예약 상태, Spark·workstation1 두 S1, admission을 순서대로 관측했다.
배치 `2324685a`가 제출됐고 LWS `67ce8e1a`의 두 Pod가 배정됐다. `progress`는 observer 준비나 native bind
전에 멈췄다. Kubernetes 원본 응답의 `v1/PodList` 항목에 `apiVersion`과 `kind`가 없었다.
두 Pod의 `ContainerCreating` 이벤트에는 scoped runtime 활성화 전의 handler 미등록이 기록됐다.

운영자 CLI는 지정 namespace의 `v1/PodList`를 확인한 뒤 생략된 항목 타입만 `v1/Pod`로 채운다.
목록에 후속 페이지가 있거나 항목 타입이 충돌하면 거절한다. 기존 멤버 selector가 namespace·rank·node·Pod UID를
계속 검증한다. 보존한 당시 원본과 중앙 Group을 로컬에서 재생해 이전 `KeyError`와 수정 후 멤버 2개,
같은 admission manifest 대조를 확인했다.

`admission.stop_key`는 원래 stop 경로가 요구하는 소문자 canonical UUID다. `--check`와 본 실행에서
다른 구성 작업 및 원격 접속 전에 검증한다. 이번 개인 준비 입력의 접두사 포함 키는 전송 전에 거절됐다.
공식 API에서 현재 revision과 새 키로 같은 배치만 중지했고, 운영자 터미널의 원래 종료 응답 해시를 exit0 두 개와 대조했다.
다음 실행부터 두 원래 child의 exit0을 함께 확인한 후 허용된 종료 필드를 비공개 증거 디렉터리에 1회 보존한다.
같은 프로세스의 반복 조회는 원래 파일을 보존한다. 이번 live 실행의 확인 해시는 원래 구조화 종료 파일과 구별한다.

중앙 `ExecutionUnknown6`/`ApiAbsent`와 Credit `Unknown`을 대조해 기존 사고 `765a42e9`를 접수했다.
원래 attempt retirement와 두 노드 격리 상태다. 원래 raw S1·종료 자료의 출처와 같은 장치의 현재 근거를
기존 기동 전 사고 경로에서 검증해야 한다. 실제 복구 조회의 custody는 비어 있고 probe는 현재성이 없으며,
결정 조회는 `409 ServingIncidentMaintenanceChanged`를 반환했다. GPU 호출·물리 반환·비영 정산은 남아 있다.
관련 11개 파일 **446개 수집·446개 통과**, 전체 저장소 **37,352개 수집**을 확인했다. 관련 회귀의
PostgreSQL은 새 `/tmp` fixture로 실행한 뒤 종료했다. 실제 관측기 기동과 전체 테스트 실행은 남아 있다.
[실제 증거와 로컬 재현](../evidence/native-s1-live-2026-11-18.json)

## 2026-11-18 실제 새 구역과 터미널 사전 검사

두 노드 입력을 실제 구역 `215eb83f/Ready3`과 배치 `df2ed691/Approved1`에 연결했다.
gateway의 기존 두 Deployment UID와 TLS를 유지했고 Ready2·재시작0을 확인했다.
새 실행 계정의 제한된 권한 25개, 새 namespace의 정책 슬롯 2개와 LWS webhook 적용 범위도 확인했다.
중앙 quota·Credit 미리보기가 통과했고 Draft는 미예약 상태다.

개발 호스트의 전용 실행 스크립트는 고정 TLS 연결을 열고 기존 개발 issuer의 단기 자격을 임시 메모리
파일로 제공한다. 실제 구성으로 `--check`를 통과했다. 이어 운영자 터미널에서 `status`,
두 번의 `authenticate`, `bootstrap`, `observe-s1`을 같은 프로세스에 입력한다.
두 S1을 확인한 뒤 같은 터미널과 driver에서 기존 admission으로 진행한다.
scope와 placement는 **2026-11-19 14:42:39 KST**까지 유효하다.
[검증과 실행 경로](../evidence/native-live-preparation-2026-11-18.json)

## 2026-11-18 관측기와 자격 발급을 연결한 운영자 CLI

`python -m scripts.run_original_native_operator --config CONFIG --config-sha256 SHA256 --directory EVIDENCE`
명령은 새 비공개 증거 디렉터리와 제어 터미널이 필요하다. `--check`는 같은 구성과 현재 연결을 검사하고,
SSH·TokenRequest·예약 전에 종료한다. 실제 구성의 사전 검사와 운영 실행은 아직 남아 있다.

- `declaration`에는 기존 native 또는 authoring profile을 넣는다. `management_plan`·
  `management_sha256`에는 기존 승인과 일치하는 plan을 넣는다. `generation`은 현재 gateway 승인 세대다.
- `central`과 `gateway`는 `origin ca_file ca_sha256`을 받는다. 운영자가 기존 경로로 확보한
  loopback 연결을 사용하며 서버 이름과 CA를 확인한다. 중앙 서버 이름은 현재 product namespace에서
  구하고 gateway 서버 이름과 CA는 현재 placement에 대조한다.
- `credentials`는 `owner_token_file operator_token_file operator_expires_at bootstrap_ca_file
  bootstrap_token_file bootstrap_expires_at native_ca_file`을 받는다. 파일 경로는 절대 경로이며
  기존 비공개 파일 검사를 적용한다. 발급기는 새 namespace의 CA 원문과 선언의 해시를 대조한다.
  실행 ServiceAccount의 현재 UID와 구역·정책·배치를 확인한 뒤 기존 Kubernetes TokenRequest를 한 번 호출한다.
  기존 실제 실행 준비에 사용한 1,800초를 요청한다. native token은 원래 caller 메모리에서
  양쪽 bootstrap에 전달되며 유효 기간은 현재 구역·운영자 자격의 기한도 적용받는다.
- `observer`는 `product product_ca_file product_ca_sha256 nodes`를 받는다. `product`에는
  `namespace namespace_uid api_selector`를 넣는다. 각 노드에는 `target_file host_impact_file
  runtime helper image_ref image_id api_server api_ca_sha256`을 넣는다. 고정 IPv4 API 주소는
  현재 Kubernetes Service 또는 Ready EndpointSlice에 대조한다. 기존 NRI/publisher lifecycle을 재사용한다.
- `admission`에는 기존 `keys policy route_pins policy_hashes stop_key`를 넣는다.
  CLI가 관측기 사전 검사에서 확인한 Kubernetes HTTPS 포트를 기존 admission에 연결한다.
  네트워크 정책 CAS는 실행 구역과 gateway namespace의 명시된 정책 경로로 제한한다.
  사용자 확인과 현재 revision 검사는 기존 admission/stop 경로가 처리한다.

동일한 터미널에서 `authenticate`를 두 노드에 마치고 `bootstrap`, `observe-s1`로 응답을 확인한다.
두 원래 S1 이후에만 `admit`으로 같은 driver에 예약을 요청한다. `progress`는 같은 LWS와 양쪽 관측기가
준비된 뒤 기존 launch를 호출한다. 공식 사용자 호출과 원문/headACK·반환·정산 확인은 같은 실행 ID에 연결한다.
`stop`은 현재 deployment revision을 사용하며 `observe-stop`에서 같은 중앙 실행을 읽는다.
원래 종료와 복구는 `observe-originals`, `rollback`, `close`, `observe-closed` 경로를 사용한다.
명령이 반환한 상태만으로 물리 반환이나 회계를 판정하지 않는다. 전송이 시작됐을 수 있으면 정상 `exit`에
두 원래 SSH 종료 증거가 필요하다. 터미널 유실은 원래 프로세스나 FD를 재구성할 근거가 되지 않는다.

실제 클러스터 읽기에서 두 기존 helper의 UID·read-only 마운트·컨테이너 신원과 현재 API backend를 대조했다.
새 실행에 필요한 전체 source·image·infrastructure·영향 범위 입력과 sudo 운영자 터미널을 확보한 뒤 새 구역을 만들어
만료 전에 실행한다. 이전 Absent 구역의 기한과 배치를 연장해 사용하지 않는다.
[검증 기록](../evidence/original-native-operator-2026-11-18.json)

## 2026-11-18 운영자 세션과 원격 root 선언

개발 호스트에서 원격 노드의 root 소유 선언을 검사할 때 로컬 사용자 UID와 비교해 거절되는 문제를 수정했다.
`prepare_original_native_inputs --author --remote-root`는 실행 전 template에 선언된 native root,
서비스 레이아웃, allocation/release source, kubelet 종료 경로의 소유자를 UID 0과 비교한다.
이 모드는 멤버가 아직 정해지지 않은 선언 검사에 쓰이며 원격 frame과 실행 시 파일 소유권 검사는
기존 로컬 프로세스 UID와 실제 파일을 대조한다.

`OriginalNativeOperatorSession`을 운영자 프로세스에서 생성한다. 입력은 기존 authoring 결과의
`rows/nodes`와 실행 범위다. 호출자는 `Current.native_current`, 현재 승인 검사, 자격 발급,
새 kubelet 신원 조회 및 기존 paired observer를 연결한다.
`ExecutionCurrent`는 사용자 API의 미예약 Draft, 운영자 API의 Ready 구역과 정책,
gateway의 승인 세대 및 전체 배치, Kubernetes namespace와 실행 ServiceAccount UID를 조회한다.

같은 세션에서 `authenticate`를 두 노드에 완료한 다음 `bootstrap`을 실행한다.
이 시점에 자격을 한 번 요청해 선언의 CA 해시와 대조하고, 노드별 TLS를 만들어 양쪽 packet으로 전달한다.
`observe-s1`은 동일한 pipe의 응답을 읽어 S1 확인·응답 대기·미전송·전송 결과 불확실을 각각 보고한다.
양쪽 S1을 확인하면 호출자는 같은 driver를 받아 기존 admission 경로를 이어간다.
준비 단계 종료에는 같은 세션의 `close`과 `observe-closed`가 있다.
실제 설치에 자격 발급·observer와 터미널 진입점을 연결하는 작업이 남아 있다.

Spark와 workstation1에서 기존 승인 helper를 통해 boot·설치 manifest·kubelet 프로세스,
GPU 매핑, 노드별 드라이버 ELF 5개와 설치 디렉터리 pin 29개, runc, kubelet 종료 경로를 확인했다.
두 노드에서 kubelet configz와 MemoryQoS 비활성 값을 읽었다.
실제 예약 전 S1과 이후 GPU 실행·반환·비영 정산은 입력을 묶은 후 검증해야 한다.
[검증 기록](../evidence/operator-native-session-2026-11-18.json)

## 2026-11-18 후속 — 독립 template 작성과 메모리 전용 operating TLS

기반 `00f1aad6`. [검증](../evidence/native-template-authoring-2026-11-18.json).
`scripts.author_original_native_template.author_node/author_pair`는
개인 시험 스크립트의 실제 독립 template 작성 로직을 공식 준비 경로로 옮긴다.
과거 template/packet을 입력받아 prefix·namespace를 바꾸는 방식이 아니다.
기존 node 준비 입력에서 `template` 대신 `authoring`을 명시한다.

`authoring`은 사용자 `draft`, 명시적 미예약 `allocation_id`, `compute_policy`,
세 bool의 `plugin_flags`, `infrastructure`, `native_binary`의 path/hash,
`pods_directory`/pin, `sandbox_limits`를 받는다. FIRST·독립 layout/asset/source·
resource/kubelet 사실·static config·image store·현재 placement는 기존 입력 그대로다.
사용자 project/pool/spec hash·선택 이미지/architecture·UID/GID·GPU 수를 대조하고,
기존 `guaranteed_resources`, `user_kubelet_fields`, compute mount 작성기,
`independent_environment`, image-store config 파생과 member compiler를 재사용한다.
leader만 기존 TLS mount 슬롯을 선언하고 arm64의 MOFED는 기존 metadata-only CDI 선언이다.
추가 RDMA device/hook·member selector/Pod ID·source/session/key·예약은 만들지 않는다.
resource/kubelet 입력에 별도 실행 신원이나 수신 CRI 정책을 넣어 덮어쓰지 못한다.

`python -m scripts.prepare_original_native_inputs --author --help`로 옵션을 확인한다.
최상위 profile은 `gpu-platform-original-native-template-authoring/v1`이고 `rows/nodes`는
같은 원래 pair다. 두 노드 작성·기존 조립 검사가 모두 끝난 뒤 기존 배타 출력/fsync를 쓴다.
이 명령도 **준비 전용이며 실제 운영자 실행 명령이 아니다**. 원래 compiler의 owner 검사도
완화하지 않았다. 합성 user-owned pin 검사는 실제 root-owned host 입력의 수용이 아니다.
현재 실제 입력은 같은 owner 조건을 만족하는 승인된 원래 실행 경로에서 검증해야 하며,
개발 사용자로 실행한 로컬 CLI의 성공을 root native 수용으로 보고하지 않는다.

`scripts.runtime_original_operating_tls.create`는 원래 v4 loopback 제어용의 새 CA와
server/controller 키를 메모리에서만 생성한다. 파일·환경변수·CLI 출력으로 비밀을 내보내거나
과거 material을 읽지 않는다. 노드마다 별도 생성하며 server SAN·서로 다른 EKU·DER pin을
기존 `observation_tls_inputs(operating=True)`에 연결한다. 공개 receipt에는 pin/기한만 있다.
호출자가 명시한 기한은 최대4시간이며 현재 실행 구역 기한 안에 들어야 한다. caller의 현재
검사와 clock을 생성 전·중·후 확인하고 철회/만료/시계 역행 시 material을 반환하지 않는다.
Python 객체 삭제를 보장된 메모리 영점화로 표현하지 않는다.
실제 native frame의 원래 tmpfs writer·상호 TLS preflight·loopback-only listener와
원래 owner/현재 권한 검사가 그대로 남는다. 새 OIDC/Kubernetes/source 자격이나 GPU 권한이 아니다.

실제 공식 GET7은 같은 Draft1 미예약·정책rev7 및 이전 scope `4ebe7670/Absent104`를 확인했다.
정책 기한 `2026-11-18 12:23:32 KST`는 이미 경과했다. Ready 전용 renew·이전 배치/FD/token
재사용·Unknown 해제는 하지 않았다. 실제 쓰기/SSH/sudo/GPU는0이며 자기 TLS 터널만 닫았다.
현재 입력 수집/원래 caller 실행 연결이 준비된 뒤 실제 실행 직전에 새 구역·정책 CAS·배치를
준비한다. 입력 준비 중 만료된 구역을 계속 복제하는 작업을 선행 완료로 반복하지 않는다.

**남은 P1:** 실제 root-owner 조건의 독립 resource/kubelet/infrastructure·source/asset 입력
수집 및 현재 gateway/관측 대상 연결, 메모리 자격/TLS를 보관하는 실제 운영자 명령→같은
원래 pair의 예약 전 S1→사용자 LWS GPU/raw/headACK/end/fence·중앙 비영 정산/반환이다.
이번 공식 작성기/로컬 TLS 시험은 이 실제 수용을 대신하지 않는다. 이후 같은P2/P3·고정RC·전체 회귀가 남는다.

관련19전체 **768수집/768실행/768통과**·신규41부분집합·실패/오류/skip/중복0·경고2다.
pytest 출력328.10초/runner329.13초이며 새 `/tmp` PG 종료·제거·2,393 source pin 동일·Ruff/format5/mypy3를 확인했다.
초기28오류·중간28중7실패/40중1실패와 직전642는 미합산이다. 전체 저장소 수집/실행은 미실시다.

## 2026-11-17 후속 — 공식 입력 조립·준비 전용 CLI와 현재 FIRST

기반 `61e1afcc`. [검증](../evidence/native-input-assembly-2026-11-17.json).
`scripts.prepare_original_native_inputs`는 과거 개인 packet 조립 코드를 공식 경로로 옮긴다.
**독립 template 자체의 작성/수집 전체나 실제 운영자 실행 CLI를 완성한 것은 아니다.**
새 명령은 준비 전용이며 SSH/sudo·S1·GPU·예약/정산을 실행하지 않는다.

`assemble_node`는 별도로 수집/작성한 `first`, `target`, `placement`, `template`,
`template_inputs`, `keys`, `link_pin`, `native`, `route_expected`, `manager_library`와
새 `attempt_id`, 관리자 `expected_subject`, 별도 `executor_service_account`,
`bootstrap_connect_address`를 결합한다. 입력을 한 번 복사해 caller의 중간 변경을 채택하지 않는다.
기존 placement DTO·기한·target 검증, `prepare_template`, asset/config/image 검증과
기존 packet 검사를 재사용한다. path/namespace/pin/resource를 자동 치환하거나 과거 packet을
rebase하지 않으며, 새 attempt의 SSH stage만 원래 고정 규칙으로 구성한다.

`assemble_pair`는 동일 배치·동일 실행 SA 이름/UID와 노드 이름·target·transport·attempt를
대조한다. 기존 pair의 준비 검사를 `bind_rows`로 공유해 새 검사기를 복제하지 않는다.
관리자 신원과 실행 신원의 기존 `management.native_current` 연결도 그대로다.
실제 배치의 사용자 Pod 계정은 **`workload`**, native 제어 계정은 **`agent-execution`**이다.
`runtime.service_account`로 native 계정을 추정하지 않는다. 명시 SA UID를 파싱하는 것은
현재 권한/자격 발급이나 그 계정 인증을 뜻하지 않는다.

준비 명령은 `python -m scripts.prepare_original_native_inputs --help`로 확인한다.
`--input`은 위 node 선언 두 개와 원래 SSH 행을 담은 owner-private JSON,
`--input-sha256`은 정확한 입력 hash, `--directory`는 새 owner-private 출력 경로다.
JSON 최상위는 `profile=gpu-platform-original-native-input-preparation/v1`, `rows`, `nodes`다.
두 노드를 모두 검증한 뒤에만 `prepared.json`·`receipt.json`을 배타 생성/fsync한다.
한 노드 오류/만료/부정합은 출력 전 거절한다. 경쟁에서는 한 번만 생성하며 부분 출력은
보존하고 재시작으로 채택/덮어쓰지 않는다. 준비 artifact/receipt를 실행 허가로 쓰지 않는다.
token·private TLS material·송신 코드 등 알려진 자격 필드는 중첩/tuple에서도 거절한다.
실행 시 자격과 operating TLS는 새 원래 caller의 메모리에만 별도로 결합해야 한다.

실제 공식 API GET7에서 같은 `4ebe7670/Ready3`·정책rev7·미예약 Draft1·배치
`544fe580/Approved1`·사용자 spec을 확인했다. 원래 중앙/gateway CA·발급자·subject만 사용하고
자기 TLS 터널2개를 닫았다. 승인 기한은 **2026-11-18 12:23:32 KST**다.
기존 승인 helper에서 공개 FIRST 수집기를 **각1회/총2회** 실행해 같은 boot·설치 manifest·
987파일과 빈 독립 native root를 확인했다. host 쓰기/GPU 호출·source·S1·DB 쓰기는0이다.
workstation1 kubelet PID는 현재 `1623817`, Spark는 `2215394`다. 과거 PID/FD는 채택하지 않는다.
현재 실행 NS/`agent-execution` UID는 추가 metadata1조회로 대조했다.
FIRST의 임시 read FD/pidfd는 수집 중 닫히며 원래 실행 custody나 물리 반환 증거가 아니다.

관련17전체 **642수집/642실행/642통과**·신규44부분집합·실패/오류/skip/중복0·경고2다.
pytest91.45초/runner92.38초·새 `/tmp` PG 종료·제거·2,389 source pin 동일·Ruff/format3/mypy2·
공식 CLI help를 확인했다. 중간18/38/636과 직전517을 합산하지 않는다. SQL68/lock·원본11·
동결45·내구92·보존35 비기동·이전33/새50 감사참조를 보존했다. 전체 저장소 회귀는 아직이다.

**다음 미완료:** 위 FIRST에 맞는 현재 독립 template/resource/kubelet/infrastructure·source/asset
입력과 관측 대상/TLS를 완성하고, 새 실행 자격·operating mTLS를 같은 원래 caller에 연결할
실제 운영자 명령을 마무리한다. 그 수명에서 예약 전 S1→같은 LWS GPU/raw/headACK/end/fence·
기존 중앙 비영 정산/반환·지원 P1을 수용한다. 준비 전용 명령이나 합성 통과를 그 완료로 올리지 않는다.
완료한 gateway·GPU-free 수명·사고 종결/변경 없는 설치를 반복하지 않는다. 이후 같은 P2/P3·전체 회귀가 남는다.

## 2026-11-17 후속 — 관리 신원과 native 실행 신원의 실제 연결

기반 `f5a8ba3d`. [검증](../evidence/native-management-binding-2026-11-17.json).
직전 gateway 인계·배치 연결은 완료 상태다. 이번에는 그 설치나 GPU-free 수명을 반복하지 않았다.

`from_inputs()`는 실행 namespace/subject를 바인딩하지만 기존 `Current.__call__()`은
원래 관리 계획의 행과 정확히 일치해야 한다. 따라서 두 코드를 직접 연결하면 SSH 전에
거절된다. 이는 로컬에서 재현한 연결 공백이며 과거 실제 사고 원인으로 소급 확정하지 않는다.

`Current.native_current(row)`로 같은 호스트/키/SSH·prefix/manifest·cluster/node/boot를
대조하고 원래 관리 행으로 기존 검사를 호출한다. 새 실행 attempt만 독립 UUID를 사용한다.
원래 계획/자격/파일 pin·현재 관리자 인증·진단 namespace/노드/클러스터 조회는 그대로다.
조회 중 native 행이 변해도 거절한다. 실행 namespace/subject/token 인증·인가는 기존 native
frame에서 수행하며 관리 조회 성공이 이를 대신하지 않는다. packet/비밀 저장·신원 가장·
새 권한·과거 SSH/FD 채택·새 회계기를 추가하지 않았다.

[기존 통합 예제](native-ssh-pair-handoff.md)의 callback은 이제 `management.native_current`다.
새 시험은 실제 로컬 CPU pipe와 TEST 인증 응답에서 새 두 attempt·별도 실행 신원·
기존 driver의 양쪽 packet 송신, 두 번째 인증 지연의 같은 handle 유지, 철회 시 첫 owner
보존/두 번째 연결 및 송신 차단을 묶어서 검사한다. 호스트/신원 불일치·자격 변경·조회 중
입력 변경의 실패 시험도 포함한다. 이는 실제 SSH/sudo/native/S1/GPU 수용이 아니다.

실제 조회는 공식 API GET5·Kubernetes metadata13개다. 기존 scope `4ebe7670/Ready3`·
정책rev7·기존 `01dd10f8/Draft1` 미예약·namespace/실행 SA/Queue UID를 대조했다.
승인 기한은 **2026-11-18 12:23:32 KST**다. 관리 `user-25cp2`와 현재 실행 SA subject를
구분해 새 callback을 두 노드에서 확인했다. 실행 계정 자격 발급/인증·SSH·sudo·GPU·DB 쓰기는0이다.
원래 중앙 CA/발급자/subject와 메모리 token을 사용하고 자기 로컬 TLS 터널만 닫았다.

관련15전체파일 **517수집/517실행/517통과**·신규24부분집합·실패/오류/skip/중복0·경고2다.
pytest89.69초/runner90.55초이며 새 `/tmp` PG 종료·제거·2,387 source pin 동일·
Ruff/format3/mypy1·SQL68/lock/원본11/동결45/내구92/보존35 비기동을 확인했다.
집중61통과·초기 sandbox61수집/23통과/38실패는 미합산이다. 초기 파일 소유자 매핑 문제는
호스트의 같은 원래 검사로 재실행했고 정책을 완화하지 않았다. 이전 감사469/새33참조를 보존했다.
이번 전체 저장소 수집/실행은 하지 않았다.

### 첫 배포판의 남은 종료 조건

기능 수나 과거 테스트 합으로 완료율/완성 날짜를 산정하지 않는다. 기반 API/CLI·정책/회계·
설치·관측 코드가 존재하는 것과 하나의 실제 실행을 통합 수용한 것은 다르다.

1. **P1:** 현재 native/관측·operating TLS 입력과 운영자 명령 완성 → 같은 원래 pair에서
   예약 전 S1 → 같은 LWS GPU/raw/headACK/end/fence·기존 중앙 비영 정산/반환·지원 다중노드/장애 수용.
2. **P2:** 같은 설치의 offline/분리 DB 역할·초기 구성과 API/CLI/worker 사용자 여정,
   다른 운영자가 배포물/runbook만으로 실행할 공식 절차 수용.
3. **P3:** 비영 데이터의 백업/격리 복원·RPO/RTO·실패/경쟁, 고정 후보 전체 회귀·배포 기록 정렬.

세 항목은 새 범위가 아니라 기존 [04 필수 계약](../handoff/sol-development/04-remaining-work.md)의
종료 조건이다. 추가 UI/GPU 종류/HA 등 선택 기능을 추가하지 않는다. 실제 GPU·정산이
아직 미수용이므로 “마무리 시험만 남음/거의 완성”으로 보고하지 않는다. 환경 복구뿐 아니라
개인 연결 코드 오류와 반복 준비도 지연에 포함된다. 다음 미완료 작업은 여전히 위 P1이다.

## 2026-11-13 구현 이력

2026-11-13 · 기반 `216e0f27` · [현재 상태](status.md) ·
[직전 pair 계약](native-ssh-pair-handoff.md).

## 이번 수정

`OriginalOperatorNativePair.from_inputs()`는 종전에는 target/attempt와 실행 namespace/subject만
묶었다. 따라서 두 번째 선언의 설치 경로·manifest·stage나 기존 typed 입력 오류를
SSH/sudo 인증 뒤에야 발견할 수 있었다. 인증 실패나 과거 GPU 사고의 원인을 이 공백으로
소급 확정하지 않는다.

기존 startup의 wire 검사만 모듈 함수 `validate_packet()`으로 추출했다. 새 검사기나
권한 제공자를 만들지 않았다. 기존 startup은 같은 함수를 호출하며 원래 PID/thread·pipe·
expected pin·단회 송신·현재 권한 callback은 그대로 유지한다.

`from_inputs()`는 caller 입력의 detached copy에서 다음을 수행한다.

1. 기존 transport 행 두 개를 검증하고 관리 신원과 실행 신원을 분리한다.
2. 노드별 설치 prefix/manifest와 해당 transport의 정확한 단회 stage를 대조한다.
3. 기존 `packet()`과 공유 검사로 양쪽 선언을 검사한 뒤에만 pair 디렉터리를 만든다.
   기존 static/image-store/bootstrap TLS 및 코드·hash 계약을 재사용한다.

선언/token/packet은 pair 객체나 디스크에 저장하지 않는다. 경로를 자동 치환하거나 과거
credential/FD를 채택하지 않는다. 준비 이후에는 기존 `authenticate_next()` 두 개와
`create_driver_once()` → `driver.bootstrap_pair_once()`를 사용한다. driver도 송신 전에
양쪽을 다시 검사한다. 준비 검사가 native의 모든 커널 사실·실행 권한·TLS 자격의 현재성을
증명하는 것은 아니며, 그 검사는 기존 실제 frame에 남아 있다.

## 현재 실제 API 상태

기존 r2 API Pod UID와 Secret UID/전체 hash, 현재 관리 subject·노드 UID/boot를 대조하고
원래 TLS CA/SNI의 loopback 경로로 공식 Client를 사용했다. 기존 개발 fixture 발급자의
서명키·issuer·두 subject를 그대로 사용해 짧은 token을 메모리에만 발급했다. 새 제공자나
계정·상위 Kubernetes 자격을 만들지 않았다. 자기 로컬 터널만 종료했다.

공식 API GET은 **9개 성공·1개 NotFound**다. 그중 현재 목록 조회 5개에서 실행12개는
모두 `ExecutionUnknown`이고 활성 engine profile 목록은 비었다. scope3개는 `Absent`다.
이 목록만으로 현재 물리 GPU·보류 Credit·미해결 사고 수를 산정하지 않는다.
후속 4개 성공 조회에서 기존 사용자 프로그램, 정책 revision5/기한
`2026-11-08T08:22:44.009577Z`, 기존 rate와 scope 이력을 보존했다.

NotFound 1개는 과거 **배치 profile** ID를 engine-profile GET에 사용한 개인 조사 코드의
종류 혼동이다. 권한 부족·node/GPU 반환의 근거가 아니며 fallback/새 자격 요구는 없다.
그 전 개인 조회 코드의 CA 파일 위치 오류와 `Client.whoami` 메서드명 오류도 별도로 보존했다.
각 오류는 공식 API HTTP 이전이며, 이를 제품 실행 실패나 테스트 성공으로 합산하지 않는다.

기존 정책 기한과 실행 구역은 현재 정상 실행에 재사용할 수 없다. `Absent` 구역에 Ready
전용 renew를 요청하거나 과거 Unknown을 Draft로 바꾸지 않는다. 실제 실행을 시작할 때
기존 공식 경로로 새 유효 scope·정책 CAS·미예약 Draft·배치/route 및 기존 gateway의
현재 구역 연결을 준비해야 한다. 만료된 승인을 무기한 연장하거나 임의 SQL로 복구하지 않는다.

## 다음 필수 묶음

GPU 없는 실제 SSH/kubelet 수명은 이미 수용했고 반복하지 않는다. 새 scope의 UID/Queue/SA·
기존 제한 gateway 접근과 현재 실행/관측 TLS, 현재 노드 선언을 한 실제 실행에 맞춰 준비한다.
그 원래 두 SSH 수명에서 예약 전 S1 → 같은 사용자 LWS의 GPU/raw/headACK/end/fence →
기존 중앙 비영 정산·반환을 수용한다. 실제 sudo는 기존 운영자 TTY이며 비밀번호를 파일/채팅으로 받지 않는다.

이번 실제 scope/정책/Draft 변경·SSH/sudo/native/S1/GPU/정산·DB 쓰기는0이다.
지원 P1, 같은 설치 P2, P3 비영 복구·고정 RC·전체 회귀와 첫 배포판 종료는 아직 남아 있다.

## 검증 기록

[기계 판독 증거](../evidence/native-pair-input-preparation-2026-11-13.json).
관련20전체파일 **688수집/688실행/688통과**·신규20부분집합·실패/오류/skip/중복0·경고2다.
pytest74.17초/runner75.02초이며 실행 전후 source pin이 같았다. 새 `/tmp` PostgreSQL은 종료·제거했다.
Ruff/format4파일·mypy2모듈, SQL001..068·uv.lock·원본11·동결45·내구92와 보존35DB 비기동을 확인했다.
비공개 감사50참조와 직전 감사26참조를 보존했다. 전체 저장소 회귀는 이번에 실행하지 않았다.

새20개는 명시적 TEST 입력으로 설치/store/config/접속 선언을 조립한다. 올바른 양쪽 입력,
잘못된 두 번째 입력16종의 연결 전 거절, wire hash 변조·caller 입력 변경·기존 디렉터리 재시작 채택 거절을 검사했다.
기존 원래 CPU Popen/pending·thread/철회·송신 유실·DB 회귀는 최종 관련 집합에 포함된다.
초기64/44/20오류는 fixture import 누락, 중간317/313/4실패는 TEST prefix 형식이 transport 정책과 맞지 않은 오류다.
TEST만 수정했고 초기/중간·직전668을 최종688에 더하지 않는다. 합성 선언은 실제 node/FD/권한 증거가 아니다.
