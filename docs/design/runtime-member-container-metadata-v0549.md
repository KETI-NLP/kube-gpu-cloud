# v0.549 — 독립 중앙·Pod 기반 첫 Create metadata 작성

기준 `ec0d0cf` / v0.548 / schema062. [현재 상태](status.md), [최종 증거](../evidence/runtime-member-container-metadata-v0549-2026-10-11.json), 기존 [member mount 작성](runtime-member-create-policy-v0542.md)과 [native Options 작성](runtime-native-options-authoring-v0548.md)을 잇는다. 수신한 Create에서 정책을 채택하지 않고, 기존 중앙 preparation과 현재 원래 Pod graph로 실행 metadata를 독립 작성한다. 새 profile/journal/source/권위/회계기는 없다.

## 계약과 구현

기존 `create_member_fields`에 선택적으로 `container_metadata: "kubelet-v1.35"`를 선언한다. `pods_directory: "/var/lib/kubelet/pods"`와 기존 termination mount 정책은 그대로다. 기존 한 필드 recipe의 동작은 변경하지 않는다. 이 선택은 Kubernetes 1.35 알고리즘에 대한 독립 운영자 선언이며 다른 버전을 자동 채택하지 않는다. 다른 minor를 지원한다고 표시하지 않으며 효과 직전 실제 노드 버전을 다시 확인한다.

선택 시 base opaque의 log_path는 비어 있어야 하고 kubelet 소유 annotation8개는 값이 빈 문자열이어도 존재하면 거절한다. 이미 승인된 값을 덮어쓰거나 incoming metadata를 다시 승인하지 않는다. 중앙 조회 전 기존 independent preflight에서 닫힌 recipe/필드/type/빈 base를 검사한다. 같은 중앙 권한·target/preparation/group/namespace/node/Pod UID·LWS/runtime graph를 전후 대조하고 동일 준비 자료/current를 재검사한 뒤 작성한다. bound startup 전에 recipe를 제거하고 기존 `inputs`를 다시 적용한다.

신규 `runtime_member_container_metadata`는 다음 다섯 annotation과 log_path만 순수 작성한다.

- container.hash: 중앙 이미지·이름과 같은 실제 Pod의 image/name에 대한 upstream 진단 hash.
- container.restartCount: 기존 first Create 계약의 `0`.
- container.terminationMessagePath/Policy: 중앙 선언 또는 API 기본 `/dev/termination-log`/`File`과 실제 Pod 필드의 정확 일치.
- pod.terminationGracePeriod: 중앙 선언 또는 API 기본30과 실제 Pod 정수의 정확 일치. 현재 공식 사용자 compiler는5를 선언하므로30으로 덮어쓰지 않는다.
- log_path: `engine/0.log`. 실제 첫 attempt가 아닌 수신 요청은 기존 wire의 engine/attempt=0 검사에서 거절한다.

삭제 유예/삭제 중 Pod, 지원하지 않는 ports/lifecycle는 조용히 생략하지 않고 거절한다. 현재 공식 사용자 compiler에는 이 두 필드가 없다. 기존 `pod_view`에 deletionGracePeriodSeconds를 포함해 이 request-relevant metadata의 전후 변화도 잡는다. status/resourceVersion 변화나 Pod 재시작 횟수는 실행 권위를 만들지 않는다.

기존 scratch/hosts 경로 작성·termination random leaf·독립 security/device/mount/options·나머지 annotations·원래 full wire/S1 custody·current/lease/CAS·원자 usage/release/원장/Credit는 유지한다. metadata/hash에는 이미지 승인·allocation/fence/물리 반환·정산 권위가 없다. helper는 파일/socket/RPC/host 쓰기나 가변 cache를 사용하지 않는다.

## upstream 기준

확인한 [Kubernetes v1.35.5 HashContainer](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/pkg/kubelet/container/helpers.go)는 이미지와 이름만 Go JSON으로 marshal하고, [DeepHashObject](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/pkg/util/hash/hash.go)와 [apimachinery v0.35.5 ForHash](https://raw.githubusercontent.com/kubernetes/apimachinery/v0.35.5/pkg/util/dump/dump.go)의 Spew byte 표현에 FNV-1a32를 적용한다. 프로그램 전체의 보안 hash가 아니다. Python은 Go JSON의 HTML/U+2028/U+2029 escape·UTF-8/control 문자와 `([]uint8)[decimal bytes]` 표현을 정확히 맞춘다. 비문자/빈 값/NUL/고립 surrogate/크기 초과는 채택하지 않는다.

[annotation 작성](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/pkg/kubelet/kuberuntime/labels.go)과 [첫 attempt/log 작성](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.35.5/pkg/kubelet/kuberuntime/kuberuntime_container.go)의 공개 원문5개·URL·SHA는 private evidence로 보존했다. TEST Go reference는 Go JSON/Spew v1.1.1/FNV를 사용한다. 실제 kubelet를 실행/호출한 증거나 allocation authority가 아니다. 별도 TEST mod/sum으로 기존 offline cache를 사용하며 native70/go.mod/go.sum/uv.lock은 변경하지 않는다.

## 시험·실제 읽기·보존

신규60 포함 관련19파일 **907 수집/실행/통과**·실패/오류/skip0·경고2·388.90초다. 최종 source1502·고유 case·전체 collection/JUnit를 exact 대조했다. 전체562파일 **15,933 수집만/전수 실행0**이다. 신규60개는 중앙·Pod 불일치/기본값/덮어쓰기/조회 전 거절/전후 변경/현재 권한 철회·원본 보존·32 경쟁·새 프로세스2·Go unicode/escaping/8192-byte 대조·수신 annotation/log/device/security/mount의 exact residue 보존·attempt1 거절을 포함한다. 기존 recipe/공식 kernel private-FD custody·member graph/central/API/원래 fullwire/S1·CDI·GPU host/release·사용자 LWS 회귀와 함께 실제 실행했다. 전체 수집과 실제 통과 수는 별도로 기록한다.

승인된 protected Rancher 자격으로 제품4 UID/spec/Ready·API/DB Pod·Secret hash·양 node UID/boot와 기존 helper를 전후 GET-only 대조했다. 실제 kubelet 버전은 양 노드 `v1.35.5+rke2r2`다. 기존 API Pod의 두 컨테이너 이미지·이름에서 개발 호스트가 작성한 hash가 Go reference와 일치했다. 이 Pod/default/이미지는 호환성 진단 자료이지 사용자 정책이나 미래 member 승인 자료가 아니다.

host/클러스터·CNI/key/token/source CAS·GPU 효과0다. image523/host544 payload699/source9 유지·새547..549 코드 설치0·source9의 최신 실제 TLS current는 직전547 증거다. 이번 공식 사용자 CLI/source TLS current 읽기0이며 과거 읽기를 이번 것으로 표시하지 않는다. 수동 SQL/보존35DB/old product API·DB 접촉0·기존 snapshot의 old namespace UID GET-only는 구분한다. 새 /tmp DB만 사용하고 종료/잔존 및 SQL001..062/uv.lock63/native70/원본11/frozen45/서명 이력·직전17증거/private2003을 검사한다.

초기 집중은 fixture의 target import 누락38error와 제한 sandbox의 기존 kernel SELF 거절8fail/53pass였다. fixture만 보정하고 실제 kernel 읽기가 가능한 같은 승인 fixture에서112pass했다. 마지막 deletion-grace 보강 전 결과여서 최종에 중복 합산하지 않는다. 독립 Go 초기 probe의 apimachinery sum 부재·module-root 오류와 개발 정적 검사 unused import는 보정했으며 동결 lock/native나 제품 guard를 완화하지 않았다. 초기 로그/원문/고유 source snapshot은 보존한다.

## 다음 필수 개발·시험

P1-O3: 이제 작성 가능한 sandbox/member mount/CDI/native Options/Create metadata를 같은 독립 first-start 선언으로 조합한다. 남은 opaque/native/caller 입력·ARM source/infrastructure·한 retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결하고, 새547..549를 포함한 coherent 설치/source current를 실제 효과 전에 확인한다. 공식 actual group/Pod selector→checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드가 필수다.

이미 공급한 CNI/key/archive와 같은 승인 범위를 재사용한다. 효과 직전 current 권한/source/scope/UID/boot/version 및 host/CNI/IPAM/log/cache/route 영향은 기존 승인과 대조한다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·합성 fixture의 권위 채택0이다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이며 첫 배포판은 미완료다. 선택 기능/완료 조건 축소는 없다.
