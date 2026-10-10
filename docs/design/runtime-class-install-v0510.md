# v0.510 — 공식 RuntimeClass 선택자 설치와 최초 native 기동 경계

기준 `9365937` / v0.509 / schema062다. 같은 사용자 Draft1/정책2와 Ready scope를 보존한다.
[실제 검증](../evidence/runtime-class-install-v0510-2026-10-11.json)을 따른다.
이번 변경은 선택자 설치의 정상 운영 경로이며 새 실행 authority profile·회계·source·SQL migration이 아니다.
기존 중앙 usage/release·원장·Credit 및 prepare/worker/native 현재 권한 검사는 바꾸지 않는다.

## 계약과 운영 명령

[`scripts/runtime_class_install.py`](../../scripts/runtime_class_install.py)는 cluster owner가
`gpu-platform-scoped` 이름/동일 handler의 RuntimeClass **한 개만** 설치한다. scheduling/overhead는 추가하지 않는다.
입력은 현재 cluster UID, 제품 namespace 이름/UID, 서로 다른 두 Linux node 이름/UID/boot/architecture뿐이다.
owner는 기존 private kubeconfig FD/native whoami로 검사한다. 자격 원문은 계획이나 stdout에 넣지 않는다.
계획·intent·원래 UID pin·receipt는 private 디렉터리의 O_EXCL/fsync 파일이다.
설치 token과 제품/cluster UID annotation은 원래 설치 시도 결속이며 사용자·GPU 실행 권한이 아니다.

```sh
python scripts/runtime_class_install.py prepare \
  --directory /tmp/NEW-PRIVATE-INSTALL \
  --kubeconfig /tmp/PRIVATE-KUBECONFIG \
  --input-file /tmp/PRIVATE-CURRENT-INPUT.json --subject CURRENT-OWNER
python scripts/runtime_class_install.py execute \
  --directory /tmp/NEW-PRIVATE-INSTALL --kubeconfig /tmp/PRIVATE-KUBECONFIG
python scripts/runtime_class_install.py verify --directory /tmp/NEW-PRIVATE-INSTALL
```

`execute`는 현재 cluster/product/node/owner를 다시 검사한다. 첫 부재 GET 뒤에도 POST 직전에 재검사한다.
flock으로 같은 계획의 협력 실행을 직렬화하며 CREATE 전에 내구 intent를 쓴다. 복구 때 원래 계획 해시도 검사한다.
응답 유실 후 같은 token/정책의 원래 관측 UID는 GET으로 확인할 수 있지만, intent 뒤 부재는 결과 Unknown으로 보존한다.
임의 POST 재전송·같은 이름의 새 UID 인수는 없다. 완료 계획 reopen은 GET-only/POST0/DELETE0이다.
`verify`는 과거 receipt 무결성만 확인하며 현재 권한/handler/GPU 권위는 false다.
`execute`의 current-selector 성공도 **선택자 metadata의 현재성**이지 미래 admission lease가 아니다.

철회는 다음 명령으로 원래 UID precondition을 사용한다. 이번 실제 pilot에서는 다음 실행을 위해 철회하지 않았다.

```sh
python scripts/runtime_class_install.py revoke \
  --directory /tmp/NEW-PRIVATE-INSTALL --kubeconfig /tmp/PRIVATE-KUBECONFIG
```

cleanup은 현재 cluster/owner를 검사하되 새 node boot나 제품 생존을 요구하지 않는다.
pin이 있으면 원래 UID만 삭제한다. CREATE 응답 유실 뒤 pin이 없으면 원래 intent/token/selector로 확인한 UID를
**DELETE 전에** 고정한다. DELETE 응답 유실/같은 이름 재생성에서도 원래 UID 외 삭제·인수는 없다.
객체404/선택자 부재는 GPU 물리 반환·fence·Unknown 예약/Credit/slot 해제 근거가 아니다.

## 실제 승인 범위와 수용

사용자의 격리 pilot 검증 승인/동일 범위 반복 승인 생략 요청 안에서 owner/환경/영향을 먼저 확인했다.
cluster `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 제품 namespace
`gpu-platform-pilot-release-v0457`/UID `d3d9de5e-9e19-42fb-97f1-72c7bd901433`, owner `user-25cp2`다.
workstation1/amd64와 spark-6bd6/arm64의 현재 UID/boot/Ready/uncordon을 고정했다.
실제 생성은 POST1/DELETE0이며 원래 RuntimeClass UID는 `9aba8580-3e6b-4b5c-aa3f-4c5c77996a4f`다.
계획 SHA는 `7e9730eb2fa5f9c8240454b0e43f1a66e3c3c452227c1d1cf477eb92f3939a84`다.
원래 UID receipt reopen은 POST0/DELETE0, 별도 현재 GET도 handler/UID/scheduling·overhead 부재를 확인했다.
객체 한 개를 보존하며 RBAC·worker·Secret·source CAS·새 Pod 생성·사용자 실행·host 설정·kubelet signal·GPU 요청·직접 DB 접속은 0이다.
제품4 UID/full-spec/Ready1·두 node UID/boot/helper·원래 endpoint를 설치 전후 대조한다.
같은 원래 API Pod의 설치 gpuctl/pinned TLS로 사용자/운영자 whoami·Draft1·정책2·placement0·현재 scope Ready5·Credit balance를 읽었다.
정상 API 내부 DB 조회와 직접 DB 접속0을 구분한다. API exec의 private stdin/devshm 자격은 정상 original process 종료 때 제거했다.
v509 scope 만료 `2026-10-11T15:08:20.940314Z`/사용자60초 상한은 유지한다. 자동 연장/새 scope 반복은 없다.

## 로컬 시험과 증거 수준

신규33개는 TEST FakeKubernetes metadata의 현재 입력 변경/철회, GET 중 변경, CREATE/DELETE 응답 유실,
Unknown 보존, 16경쟁 단일 POST, 원래 UID pin/reopen/조건부 철회, 재해시 계획 확장 거절을 검증한다.
cleanup의 실제 cluster DELETE 시험은 이번 실행에서 하지 않았다. 합성 원문을 실제 node/GPU 권위로 쓰지 않는다.
최종 관련7파일 **172 수집/실행/통과**·신규33·289.90초/JUnit289.787초·fail/error/skip0·경고2다.
전체532파일 **14,579 수집만/전체 실행0**·수집4.28초다. 전체 수집은 전체 실행이 아니다.
새 `/tmp` PostgreSQL만 사용하고 종료/제거를 확인한다. 보존35DB는 접속·시작·migrate하지 않는다.
기존 source1448/native70·SQL001..062/uv.lock63·원본11·동결45·서명 이력·직전 private143 SHA를 보존한다.
신규 script/test2를 포함한 source1450을 시험 전후 고정한다.
초기 잘못된 시험 파일 경로의 exit4/실행0, 별도 집중31·보완 전 관련170은 최종 관련 통과 수에 중복 가산하지 않는다.
초기 광역 파일 검색의 무관한 backup 디렉터리 권한 오류를 보존했고, 정확한 원래 검색 pidfd에 SIGINT1회/terminal130으로 끝냈다.
이는 디렉터리 읽기이며 DB 접속·시작·migrate가 아니다. 이후 검색은 제품 저장소로 한정했다.

## 최초 startup의 미완료 의존성 — 다음 P1-O3

현재 whole 입력의 `runtime_kubelet_command.inputs`는 `startup.execution`이 없는 시작을 거절한다.
`runtime_gpu_host_execution.inputs`는 실제 execution/binding/Pod UID와 전체 RunPodSandboxRequest 및
CreateContainerRequest template을 미리 요구한다. 실제 관측 sandbox CID만 후속 결속한다.
`OriginalKubeletIngress`는 이미 준비된 원래 execution 하나에 연결된다.
따라서 선택자를 만든 것만으로 실제 LWS 생성→Pod UID→전체 CRI 입력→first native startup 순서가 해결되지는 않는다.
protobuf 필드/맵 순서 정규화는 이미 구현돼 있으므로 재구현하지 않았다.
없는 미래 Pod UID/wire를 fixture로 채우거나 metadata receipt로 node 전환을 시작하지 않는다.

다음은 같은 Draft/scope의 현재 placement/engine을 정상 API에 연결하고, 실제 group/attempt/Pod UID/full wire의
생성 순서와 최초 startup을 구현·실패/경쟁/재시작 시험으로 연결하는 것이다.
완전한 원래 source/native/permission/driver 입력의 공식 whole/current 결속 뒤 승인 workstation1 한 node
checked 전환/first whole/비소유 packet/조건부 원복을 수행한다. RKE2/containerd 전체 재시작·다른 node 전환은 없다.
이어 양 arch CNI/실제 NP·지원 GPU·독립 raw/archive/headACK/재전송/current/철회·물리 반환,
동일 사용자 LWS의 기존 비영 usage/release·원장·Credit 정산/멀티노드→같은 P2 사용자/복구→P3 운영/RC/전체 회귀다.
선택 UI/부가 기능·새 회계·목표 축소·Unknown 강제 해제 없이 첫 배포판 목표를 유지하며 아직 완료가 아니다.
