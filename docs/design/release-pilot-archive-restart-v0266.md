# pilot 원문 보관과 동일 PVC 재시작 검증

2026-10-02 KST, 기준 `a1b8989`, 검증 증분 v0.266이다. 제품 package 소스 v0.263·실제 image v0.259와
schema062는 바꾸지 않았다. [증거](../evidence/release-pilot-archive-restart-v0266-2026-10-02.json),
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md)를 함께 본다.

사용자가 승인한 공개 JWKS 회전과 제한된 host 설정 읽기를 실행했다. 기존 공식 CLI/중앙 경로로 원문16건을 실제
영속 archive에 보관·검증하고 source readback/witness와 같은 PVC의 새 API 프로세스에서도 일치를 확인했다.
이는 종료된 진단 source의 원문 보관 수용이다. node-side ACK·실제 사용자 LWS 전체 현재성·독립 allocation/fence·
GPU 실행/비영 정산이나 첫 배포판 완료는 아니다. 새 회계기·권위·제품 기능을 추가하지 않았다.

## 승인 재사용과 현재 권한

이번 사용자 응답은 대기 중인 두 범위의 실행 승인으로 적용했다. 같은 대상·영향의 일반 개발/시험·재시도·공식
멱등 재개는 작은 단계마다 다시 승인받지 않는다. 같은 격리 pilot namespace/issuer·operator/user 주체·1시간 TTL·
공개 JWKS만의 공식 회전도 필요한 반복 검증에서 재승인 없이 수행한다. 현재 권한·UID/RV·보존 조건은 매번 재검사한다.
다른 클러스터/issuer/주체·역할/TTL 확대·새 host 권한/observer·runtime 정책 변경·삭제·민감 데이터 목적지 변경은
기존 승인과 변경분을 대조한다. 이 기록이 새 권한이나 기술적 RBAC를 생성하는 것은 아니다.

## 실제 인증과 원문 보관

공식 OIDC prepare→server dry-run→Secret UID/RV CAS로 공개 JWKS만 변경하고 known UID issuer Pod 하나를
교체했다. 14:29:40 UTC receipt를 수용했으며 OIDC TLS·DB 역할·제품 네 개/Secret·archive 설정은 유지했다.
signing key는 메모리에서만 생성했고 공개 key만 cluster로 전달했다. 새1시간 operator/user token은 owner-private
`/tmp`에만 보관했다. 원래 API CA/Host/SNI를 검증하는 공식 CLI `whoami`가 두 주체를 실제 인증했다.

기존 Gap session `82757bc8-19ff-4b40-adfe-989be38c3e30`의16개 sequence에 intent/verify용 멱등 key를 먼저
private manifest에 보존했다. 공식 CLI32개 변경은 기존 current admin 심사·중앙 불변 이력/감사를 통과했다.
14:33:43 UTC 같은 store `0e49896a-92e8-48c3-a915-44f2dc30bc48`에 객체16개가 있었다. purge는 실행하지 않았고
hot raw·envelope·receipt를 유지한다. runtime의 native TLS/password DB READ ONLY 감사에서 schema62·
예약/hold Released4/Unknown1·usage/ledger0을 전후 대조했다. 이0을 실제 사용자 비영 정산 완료로 해석하지 않는다.

source HTTPS readback의 registration/raw/envelope/receipt16개를 보존 operator 사본과 canonical byte/hash 단위로
대조했다. 기존 공식 `observation_outbox flush --verify-archives`의 새 프로세스는 delivered0/ACK16/raw16·
quarantine false였고 operator 사본에 불변 witness16개를 보존했다. 노드 원본 ACK는 이번에 조회하거나 변경하지
않았다. 과거 node ACK0을 현재 값으로 보고하지 않으며 operator 사본 ACK16을 node ACK로 바꾸지 않는다.

## 동일 저장소의 API 재시작

현재 API Pod UID `e03db97a-e907-42a1-81fe-3c66007969f6`만 UID 조건부 DELETE했다. 14:38:25 UTC
같은 ReplicaSet `ee2c4d6f-3d40-4094-8e1e-03a8202852de`의 새 Pod
`2bab6365-ce8f-4c69-a569-629da7843d0f`가 Ready/restart0이었다. 동일 archive PVC/PV UID·store와
worker3개의 Pod/RS/image 신원·제품 spec/Secret을 대조했다. 새 image 반입이나 rollout·PVC 재설치는 하지 않았다.

새 Pod UID를 고정한 TLS passthrough에서 source16개·witness16개·Gap/head16/hash를 다시 확인했다.
새 공식 flush도 delivered0이며 같은 사본 DB SHA를 유지했다. API에서 marker/object16의 hash·bytes·inode·owner/mode와
READ ONLY 회계 상태가 같았다. 동일키 intent/verify2개 응답 재개를 확인했고 현재 user는 archive 변경을
Forbidden/exit3으로, 만료된 옛 operator는 Unauthenticated/exit3으로 거절됐다. 과거 멱등 응답의 ArchiveIntent를
새 현재 상태로 해석하지 않으며 source의 fresh readback은 ArchiveVerified16/hot16이다.

14:42:38 UTC 최종 수용 뒤 이번의 두 exact owned loopback tunnel을 정상 종료했고 terminal exit0을 확인했다.
관측 원문/PVC·역사 source/key/outbox·Unknown을 보존했다. 외부 backup custody·HA나 node ACK/currentness 수용은 아니다.

## 제한된 실제 host 설정 읽기

현재 cluster/namespace·subject·두 GPU node UID/boot·기존 toolkit Pod/controller/container와 readOnly `/host`를
전후 대조했다. 승인된 `config.toml` 하나만 최대1MiB로 읽었다. helper의 dd 호출4회는 읽기 단계에서 실패했고
helper 내부 Python3도 없었다. 새 package/binary를 설치하거나 다른 파일로 확대하지 않았다. 이미 있는 host
`/usr/bin/python3`를 기존 helper의 `chroot /host`에서 `-I -S -B`로 실행해 site/customize/pycache를 끄고
O_NOFOLLOW/O_NONBLOCK FD·regular/single-link·size·inode/mode/uid/mtime/ctime 전후 검사를 수행했다.

14:40:09~14:40:14 UTC 두 노드 각각 두 번 읽은 metadata/SHA가 일치했다. 원문은 parent subprocess의 메모리
capture로만 받고 기존 `project`의 고정 allowlist 결과만 출력·저장했다. host 설정 원문/registry 비밀은 저장하지 않았다.
한 차례 안전 검토는 원격 child stdout의 원문이 파일에 저장될 가능성을 우려해 실행을 거절했다.
우회 실행하지 않았으며 local fixture3개로 parent stdout/stderr의 원문·비밀 제외를 검증한 뒤 재검토가 허용됐다.

두 입력은 동일 SHA `7861bf26af42bff617defe33c8586847fa07698317c9bab46611ee8bcecb03fe`·1962bytes·v3다.
imports는1개이고 추적하지 않았다. 선택 handler4개는 runc/runhcs/nvidia/nvidia-cdi다. 이 파일의 NRI table/validator는
생략돼 bool은 null이고 required 개수는0이다. imports/native defaults/실행 binary를 해석하지 않았으므로 NRI나
외부 집행기의 부재를 단정하지 않는다. 실제 fence/deadline/물리 반환·정산 flag는 false다. socket 접속·plugin 등록·
새 observer·runtime/노드 설정·GPU 변경은 없으며 파일 읽기의 atime 갱신 가능성만 있다.

## 시험과 실패 기록

제품/시험 source 변경·신규 제품 시험은0이다. 최종5파일 관련 수집/실행/통과104/104/104·53.01초·exit0·
실패/오류/건너뜀0·경고2다. 전체5,860은1.57초 수집만이다. 로컬 TLS/새 `/tmp` PostgreSQL fixture와 actual
pilot를 구분하며 보존35DB는 시작/migrate하지 않았다. private collector의 fixture3개는 pytest104에 더하지 않는다.

첫 인증 명령의 `me` 오기는 exit2·API 호출0이며 공식 이름 `whoami`로 보정했다. post-restart private 진단은
제품의 Forbidden을 PermissionDenied로 잘못 기대해1회 실패했고 실제 계약으로 보정해 같은 key로 재개했다.
첫 tunnel 종료 진단은 sandbox의 process 목록 격리로 실패했고 exact owner/argv를 외부에서 확인해 정상 종료했다.
실패·거절·재시도를 성공 수에 더하지 않는다. 원본11·동결45·SQL/lock63·제품 payload를 유지한다.

## 다음 필수 개발과 시험

P1-O2의 archive/same-PVC 재시작 증분은 수용했다. 다음은 기존 node-side relay/내구 ACK 재시작과 실제 사용자
LWS 전체 source/session/rank/Pod UID·철회/epoch/currentness다. 원래 Gap은 유지하고 새 실행으로 과거 누락을
소급 증명하지 않는다. O3는 미해결 imports와 실제 source-side 집행 profile의 읽기 범위/영향을 검토하고,
우회·단절·독립 기한·모든 generation의 반환 증거와 같은 LWS의 비영 중앙 정산을 수용한다. 이번 설정 선언을
allocation/fence 권한으로 등록하지 않는다. 이어 지원 GPU 다중 노드·같은 설치 P2/P3·고정 RC 전체 회귀다.
선택 기능이나 이미 완료한 설치/회전/반입을 불필요하게 반복하지 않으며 첫 배포판은 아직 미완료다.
