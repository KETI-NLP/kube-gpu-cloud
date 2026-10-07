# v0.433 실행 TLS 연결 보정과 실제 Rancher 조회 수용

기준 `9c70a5b6f16fbd4138179eb4649ddbe7e10e2927`/schema062.
[검증](../evidence/runtime-execution-tls-v0433-2026-10-08.json)을 따른다.

## 문제와 계약

승인된 Kubernetes URL은 Rancher의 `/k8s/clusters/local` proxy 경로를 포함한다.
기존 실행 설정의 root-only 검사는 이 실제 경로를 거절했고, source/운영자/Kubernetes 전송은 host DNS에 의존했다.
bootstrap에서 이미 검증한 shared literal TLS primitive를 기존 전송에 연결했다.
새 observer/provider/회계기·source/session/history 생성·migration은 없다.

기존 source v1·실행 v1의 닫힌 transport에 선택 `connect_address`만 추가한다.
canonical IP 문자열만 허용하고 hostname/공백/비정규 IP/scoped IPv6/unspecified/multicast/null/bool은 I/O 전에 거절한다.
override는 HTTPS와 CA pin을 요구한다. authority의 HTTP loopback legacy는 그대로지만 override는 금지한다.
source/운영자는 같은 origin·CA·literal destination이어야 하고 token 경로/실제 값은 여전히 별개다.
일반 사용자나 incoming Pod가 아니라 trusted 운영 입력이다. source/head 현재성·native/current 권한은 그대로다.

Kubernetes 실행 URL은 root 또는 정확한 `/k8s/clusters/[a-z0-9][a-z0-9-]{0,62}` 경로만 허용한다.
임의 prefix·상대/중복/percent/traversal·추가 하위 경로·query/fragment는 거절한다.
source/permission authority의 root-only origin 정책은 변경하지 않는다.
기존 cluster/node/ns UID·boot·현재 권한·CAS/멱등/불변 이력 검사는 보존한다.

shared HTTPS handler는 socket 목적지만 바꾼다. 원래 URL/HTTP Host/SNI/hostname·CA 검증은 유지한다.
ambient proxy/tunnel/redirect를 허용하지 않고 DNS/hosts/host namespace를 수정하지 않는다.
AuthorityRemote는 고정 목적지 property 변경을 요청 전에 거절한다.
Kubernetes CA hash와 SSL trust는 한 번 읽은 같은 bytes로 만든다. 기존 projected CA/token 파일 호환성은 유지한다.
원래 token descriptor/REST path/status 검사는 유지하며 404는 단지 API 응답이다.

## 최종 로컬 시험

고정1,317·관련13파일·네 disjoint shard, source/새 offline7제품31의존성 prefix 각각 **366 수집/실행/통과**다.
신규54 양쪽 통과·원래4 Popen씩 terminal·raw ID 동일·128.705/124.164초·실패/오류/skip0이다.
실제 loopback TLS에서 allocation/release/Kubernetes의 Host/SNI·잘못된 CA/hostname·redirect/proxy 거절을 확인했다.
원래 source/outbox의 실제 TLS 응답 유실 뒤 create=False reopen·lookup-before-retry·POST1·불변 raw를 확인했다.
그 시험의 중앙 receipt/native/OS 양성은 TEST이며 allocation/fence/실행/정산 권위는 false다.
닫힌 proxy/optional 목적지·별도 token·누락 source 무생성·CA path 교체 경쟁도 검증했다.
기존 권한 철회·32 경쟁자·현재성/지연·Known/Unknown·worker 재시작 회귀를 포함한다.
로컬 PostgreSQL은 새 /tmp fixture만 사용했고 보존35DB는 접촉하지 않았다.

635payload/module389·별도 -I 제품 import·Ruff/format1,153/mypy559·보호63/11/45/native62/history·v432 private182 통과다.
TEST dependency/peer bridge는 남고 공식 all-child wheel-only 사용자 여정은 재실행하지 않았다.
전체458파일 **11,661은 수집만**·전체 실행/통과0이다.
예비216 중215 통과/TEST bad-CA 파일 mode1 실패는 기존 product guard를 유지해 교정했다.
교정 신규54 통과·Ruff/import/lambda·private helper wrapper/계획 파일명 오류를 별도 보존하고 최종 수에 합산하지 않는다.

## 실제 pilot와 영향

같은 cluster/두 node UID·boot/Ready·주체·namespace/API350·원래 mount/pin을 효과 전후 대조했다.
동일 승인 hostPID/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/exact parent RW 임시 Pod다.
privileged/hostNetwork/SA token/GPU resource는 사용하지 않았다. NET_ADMIN/NET_RAW를 추정하지 않는다.
해당 Pod UID egress는 원래 Rancher `10.1.92.12/32 TCP443`뿐이며 기존 URL/SNI/CA를 유지한다.
자격은 같은 격리 system namespace private emptyDir에 한정했다. capsule에 자격/키0·host token0이다.
고정635payload/27 entrypoint/원래 image를 새 content-addressed leaf에 한 번 설치했다.
새 daemon/unit/source/S1을 만들거나 시작하지 않았다. 기존 leaf/네 S1/log/prefix·pin/history는 보존됐다.

새 설치본의 concrete KubernetesHTTPS에서 **정상 GET5**로 원래 두 node와 세 namespace UID를 확인했다.
잘못된 hostname TLS와 token 경로 제거 뒤 요청은 거절됐고, missing Pod의 404는 그대로 보존했다.
실제 source/permission authority 요청·GPU/user LWS·fence/물리 반환/비영 정산 검증은 아니다.
Pod create1/label CAS1/policy create1/known UID delete2·별도 server dryrun2다. host exec/self-review 전체 수는 추정하지 않는다.
임시 Pod/정책/private 자격만 정리했고 독립 RO helper가 네 원문과 새44files/hash·자격 부재를 대조했다.
DNS/hosts/setns/host namespace 설정 변경0·API/worker/DB/RBAC/source/key rollout0·보존35/managed PostgreSQL 접촉0이다.
기존 Unknown 예약/Credit/slot/source는 변경하지 않았다. 중앙 usage/release/원장/Credit만 사용하며 중복 회계는 없다.

## 다음 필수 개발·시험

P1-O3 original source/session·signed first/restore custody를 기존 공식 등록/키/내구 경로로 공급한다.
custody 부재를 matching metadata/Known으로 채우거나 새 source로 과거 Gap/Unknown을 소급 증명하지 않는다.
같은 정식 host 환경에서 적격 사용자 LWS·original RPC/native/current central의 최초 실행/응답 유실/worker 재시작/drain을 검증한다.
이어 actual GPU/whole-owner 소실·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드/진척·ETA다.
same P2 offline 분리 DB/API/CLI/worker 여정 → P3 배포·장애·복구/RC·최종 전체 회귀로 종료한다.
첫 배포판 미완료이며 동일 승인 범위를 반복 질문하지 않는다.
