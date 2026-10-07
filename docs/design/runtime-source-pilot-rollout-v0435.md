# v0.435 최신 source 경로의 실제 pilot 배포

기준 `46af491b7490c566d8c0a9f18c905de3ba5b4fc9`/schema062.
[검증](../evidence/runtime-source-pilot-rollout-v0435-2026-10-08.json)을 따른다.
첫 배포판은 미완료다. 실제 제품 이미지435와 actual AMD node capsule433은 별개다.

## 같은 릴리스로 실제 배포

actual API350에는 v434의 공개 source 등록 조회 경로가 없었다.
기존 공식 `update_release_pilot_runtime.py`의 닫힌 릴리스 목록에 v0.435만 추가했다.
현재 주체/cluster/namespace/node UID·boot·권한, Deployment UID/resourceVersion CAS,
기존/desired/foreign 상태 구분·응답 유실 재개·멱등·전체 대상 사전 검사와 non-release 비교는 유지한다.
새 API/회계기/SQL/권한 완화는 없다. 신규 parametrized 사례3은 응답 유실 재개 및 schema062 dry-run/apply 보존이다.

제품4개가 같은 private-input Secret의 release manifest를 사용하므로 API만 다른 manifest로 바꾸지 않는다.
같은 제품 namespace `gpu-platform-pilot-release-v0235`의 API와 worker3을 공식 CAS 경로로 묶어 갱신했다.
공유 Secret은 release.json 및 config의 release 값만 변경했다. schema062는 그대로다.
DB/OIDC/TLS/cursor/catalog/scope/DSN·archive 설정/기존 mount와 PVC2 UID/Bound를 보존했다.
worker의 정상 rolling restart 영향은 범위에 포함된다. DB/OIDC Deployment·RBAC·host 설정·GPU workload는 변경하지 않았다.

기존 로컬 image350 config ID/20 layers를 확인하고 네트워크/pull 없이 제품7 wheel의 image435/23 layers를 만들었다.
제품 원문은 기준 commit의 v434와 같고 operational script/TEST는 이미지에 들어가지 않는다.
image config ID는 `sha256:ec20c09805774e4ea5ed70ec8572de8fdc38ea088efdf930f1949fdffa6d23d4`다.
이는 registry digest가 아니다. 실제 containerd의 OCI index manifest digest와 ref/content 검증을 별도로 기록했다.
127MiB 미만 gzip/원래 tar hash, 원래 base 불변·636 payload·제품7/의존성31·Python3.12.14·27 entrypoint를 검증했다.

동일 승인 workstation1/system namespace/10.1.92.1:18766 TLS·10.1.92.11/32 peer로 artifact1개를 전송했다.
ConfigMap/Secret/NetworkPolicy/import Pod4는 server dry-run 뒤 기존 내구 journal/현재 권한으로 생성했다.
원래 import Pod의 Succeeded/exit0·ref/content 검증 후 no-hostPath CPU smoke도 원래 UID/exit0으로 수용했다.
공유 Secret 및 Deployment4의 server dry-run 뒤 실제 CAS rollout을 완료했다.
4개 모두 정확한 Deployment→ReplicaSet→Pod UID·image ID·전체 init/일반 container 상태·restart0을 확인했다.
멱등 rerun은 같은 Pod/ReplicaSet rows를 유지한다. 실제 fault/응답 유실 주입 시험을 한 것은 아니다.

product UID10001에서 최신 모듈9개 원문 SHA와 prefix·현재 CA/leaf·TLS health200을 확인했다.
새 등록 조회 GET2는 미등록 자격을 실제 `SourceUnauthenticated`/401/Bearer로 거절했다.
이는 유효 source 자격의 공개 등록 양성, 최초 source 공급, signed custody 또는 GPU 권위 수용이 아니다.

## 중앙 상태와 보존

배포 전후 같은 pilot의 gp_api native TLS/password·읽기 전용 transaction으로 aggregate를 대조했다.
Unknown 예약1/hold1·credit exposure tenant1·eligible group0·usage/ledger0·schema62와 공통 aggregate는 같았다.
실제 allocation source/registration/session 및 release source/session은 현재 모두0이다.
과거 등록을 복구/회전하거나 실제 권위 원문이 있다고 가정하지 않는다. 새 source는 과거 Unknown을 해제하지 않는다.
조회는 비원자 전후 aggregate 대조이며 Unknown 전체 행 바이트 snapshot을 증명한 것은 아니다.
수작업 SQL writes/migrate0·보존35DB 접촉0이다. 로컬 TEST DB는 새 /tmp PostgreSQL만 사용했다.

원래 내구 journal에 기록된 임시5 객체만 UID 조건부로 삭제·부재를 확인했다.
삭제 reply 직후 부재/정리 완료를 추정하지 않고 같은 journal에서 후속 관측을 기록했다.
전송 listener와 임시 이름5개가 없고, /tmp 임시 자격 복사3개를 삭제/fsync했다.
복사 삭제의 복구나 secure erasure는 보장하지 않는다. 원본 자격·이미지·private forensic plan/receipt는 보존한다.
독립 RO helper로 기존 네 S1/log/prefix·latest node capsule433·원래 mount4635/pin/부분 root/설치44files를 대조했다.
runtime-custody는 여전히 없다. 새 source/key/outbox/S1·host config writes0이다.
승인된 hostPID/Unconfined/세 capability/RO host root/RW exact parent는 계속 같은 범위로 적용한다.
이번 import는 기존 별도 no-new-capability 경로다. NET_ADMIN/NET_RAW·새 target/RBAC 확대 해석은 없다.

## 실제 수행한 검증과 한계

고정1,319 파일·관련13파일 네 disjoint shard에서 source/새 offline prefix 각각 **358 수집/실행/통과**다.
원래4 Popen씩 terminal/JUnit·65.824/65.485초·fail/error/skip0이다. 설치본 module346은 새 prefix다.
raw ID354 동일·기존 import-time random X509 parameter4만 exact SAN/CA/not-before/not-after4조건으로 정규화해358 일치다.
원래 JUnit·cert parameter SHA/의미를 보존한다. TEST dependency/peer bridge와 공식 all-child 사용자 여정 미수용은 명시한다.
Ruff/format1,155/mypy560·SQL/lock63·원본11·동결45/native62/history·직전 v434 private94 대조가 통과했다.
전체459파일 **11,705는 수집만**·전체 실행/통과0이다. CPU smoke/실제 API GET은 pytest 통과 수에 합산하지 않는다.
사설 adapter의 Containerfile/import-path/indentation/log-name/manifest mode/응답 본문 기대 오류와 이른 Running 검증,
아직 부재가 아닌 cleanup receipt 시도를 보존하고 최종 수에서 제외했다. 계약·실제 API·CAS 검사는 완화하지 않았다.

다음 **P1-O3 원래 node-bound 등록/키·지속 자격 공급→FIRST source→signed first/restore custody→적격 사용자 LWS**다.
현재 Unknown의 원래 신원·권위 이력은 독립 조사/집행으로 검증하며 SQL·새 tenant/project·timeout으로 우회하지 않는다.
같은 native/RPC/current central에서 최초 실행·worker 재시작·응답 유실·drain을 수용한다.
이어 actual GPU/whole-owner 소실·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드/진척·ETA,
same P2 offline split-role 사용자 여정→P3 배포·복구/RPO/RTO·RC·최종 전체 회귀가 필수 종료 조건이다.
API350 보정 배포를 다음 티켓으로 반복하지 않는다. 추가 선택 기능 없이 동일 승인 범위의 필수 작업을 계속한다.
