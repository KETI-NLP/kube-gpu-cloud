# v0.247 실제 관측 원문과 중앙 ACK 연결 검증

2026-10-02 KST. 기준 commit `806f3b5`, DB schema062다. 공식 outbox CLI에 pinned CA와 loopback TLS
전송을 구현하고 v0.246에서 보존한 실제 NRI 자료를 기존 중앙 수신 경로로 연결했다. 원문16건과 ACK prefix16,
응답 유실 주입 뒤 새 CLI 프로세스의 재개 및 멱등 재실행을 확인했다. 이것은 P1-O2의 중앙 수신 증분이며,
내구 archive·현재 실행 전체 관측·독립 allocation/fence·사용자 정산 수용은 아니다.

[현재 상태](status.md) · [증거](../evidence/release-observation-central-relay-v0247-2026-10-02.json) ·
[선행 실제 capture](release-pilot-fresh-capture-v0246.md) · [수정계획](release-simplification-revision-plan.md).
제품 네 Deployment는 v0.244이고 capture observer는 v0.245다. 이번 workspace CLI와 새 wheel을 실제 pilot image의
rollout으로 표시하지 않는다. 개발 호스트 Python3.12.10의 전송이며 target image Python3.12.14 검증을 대체하지 않는다.

## 기존 경로와 공식 TLS 전송

`ObservationRemote`는 기존 outbox의 session/receipt lookup, signed batch POST, archive protocol/receipt 조회를
옮겨 재사용한다. outbox schema·서명 envelope·ACK 알고리즘·중앙 회계는 바꾸지 않았다.
CLI에는 `--ca-file`, `--ca-sha256`, `--connect-address`를 추가했다. CA는 기존 bounded/no-follow/hash 검사로 읽고,
명시한 loopback IP로 연결해도 원래 origin의 Host·SNI·인증서 hostname 검증을 유지한다. proxy와 redirect는 금지한다.
HTTPS의 기존 system CA 사용은 호환 유지하며 loopback override는 pinned CA가 있어야 한다.

userinfo/path/query/fragment 또는 비정상 port가 있는 origin, 불완전 CA pin, non-loopback override는 전송 전 거절한다.
기존 bounded/strict JSON decoder를 유지한다. 특정 session/receipt/archive의 GET404만 부재로 처리하며,
catalog/protocol의404와403/500/redirect는 오류다. 부재 처리는 GPU 반환이나 실행 중단 증거가 아니다.

운영 재현은 owner-private 파일과 현재 target/권한을 확인한 뒤 아래 공식 명령을 사용한다. 실제 값은 private에
유지하며 token이나 raw를 문서에 넣지 않는다. port-forward의 수명은 호출자가 관리하고 원래 서비스 hostname을 사용한다.

```bash
.venv/bin/python -m gpu_platform_agent.observation_outbox flush \
  --directory /absolute/private/retained-outbox \
  --registration /absolute/private/registration.json \
  --url https://original-service-hostname:local-forward-port \
  --token-file /absolute/private/source.token \
  --ca-file /absolute/private/api-ca.pem \
  --ca-sha256 reviewed-ca-sha256 \
  --connect-address 127.0.0.1
```

archive가 구성된 설치에서는 `--verify-archives`를 별도로 요구한다. receipt ACK만으로 raw를 삭제하지 않는다.

## 실제 수신과 재시작 검증

현재 owner·cluster/product namespace·node UID/boot·helper UID/imageID를 재검사했다. 이미 승인된 공개 JWKS 회전의
공식 prepare→server dry-run→apply를 수행했다. signing key는 클러스터에 보내지 않았다. node의 정확한 closed
SQLite 파일만 읽어 private 사본을 만들었으며 socket 접속·host 쓰기·새 권한/PVC·protected key 반출은 하지 않았다.

source `36538c09-0b09-4b98-8331-0a7a1e5b9255`/epoch `e923a19c-26ad-44c6-9245-bb0c828bb665`의 기존 서명·
원문16·head 연속성을 inspector로 검증했다. 현재 operator API의 CAS/멱등 source 등록과 동일 요청 재실행은
revision1·같은 registration digest를 반환했다. 공개 API bootstrap에는 기존 private 진단 helper를 사용했으므로
P2의 전체 공식 사용자 여정을 완료했다고 주장하지 않는다.

실제 중앙에서 첫 POST가 commit된 receipt를 받은 직후, local ACK 전에 client OSError를 주입했다. 이 주입은 실제
network packet loss나 중앙 crash 실측이 아니다. 중앙 head1·사본 ACK0을 독립 재확인하고 새 공식 CLI 프로세스로
재개했다. 첫 flush는 exit0/delivered16/ACK16, 두 번째는 exit0/delivered0/ACK16이었다. raw16은 그대로 보존했다.
첫 receipt의 일치와 기존 receipt lookup 재개를 확인했다. actual HTTP 전체 audit 없이 POST 횟수를 단정하지 않는다.
별도 로컬 TLS 시험은 commit 후 연결을 끊고 새 outbox에서 lookup으로 복구해 POST1회를 직접 계수했다.

공개 operator raw API의16개 batch와 독립 verify-full READ ONLY DB의 raw/envelope/registration을 보존 사본과
canonical byte 단위로 대조했다. 모두 exact하며 마지막 head는
`7ab5e6e9f0d4df3aeb79a59f4958d4824f09c4d4e1a60fb31bb23b1e1d8a0aaf`다.
terminal은 원래 `Gap/LocalClose`이고 `wire_preserved=false`다. NRI projection 보존이지 전체 protobuf wire 보존은 아니다.

중앙 receipt의 `Accepted`는 내구 수신·sequence 처리 결과이며 session의 `Gap`과 다른 의미다. 02:56:03 UTC 현재성
판정은 Gap·node/event Unknown·allocation_generation null, 회계/실행/반환 권한false였다. 등록 신원이 current인 것과
observer가 현재 생존하는 것도 다르다. source는 종료된 진단 LWS에 묶여 있고 public ServingObservationLink·admission·
정산은 미수용이다. 30초 canary를 사용자 실행 전체의 연속 수집기로 표시하지 않는다.

중앙 hot DB 수신은 성공했지만 archive protocol은 enabled=false이고 witness0이다. `--verify-archives`는
ArchiveProtocolUnavailable/exit1로 거절되며 ACK16/raw16을 유지했다. operator 사본의 ACK16과 노드 원본 ACK0도
구분한다. 노드 original SHA는03:02:28 UTC 재확인에서 복사 전 SHA와 같았고 protected source/key/outbox를 보존한다.

독립 DB 감사는02:56:05 UTC schema62, Released4/Unknown1 예약·hold, usage/ledger0을 확인했다. allocation/release
authority source는 각각0이었다. 기존 `postgres-current-head-v1` provider와 API는 이미 구현돼 있으므로 API 부재로
오인하지 않는다. 실제 독립 출처 등록·적격 자료·same-attempt reviewer 정산이 남은 조건이다. 직접 SQL 변경·Unknown
해제0이며 source 등록과 원문 저장은 기존 공식 중앙 API를 통해서만 수행했다.
03:02:28 UTC의 별도 GET에서는 제품4개 Available/Ready·restart0과 v0.244 image를 확인했다. 이 시점에 DB는 재조회하지 않았다.

## 실패 기록과 로컬 검증

초기 sandbox 실행은 network EPERM으로61통과/20오류였다. 허용된 새 `/tmp` socket fixture로 실행한 첫 cohort는
80통과/1실패였으며 TLS fixture가 envelope의 batch 내부 session/sequence를 잘못 읽은 결함을 고쳤다. 보정 후81/81은
최종 관련178과 겹치므로 합산하지 않는다. 실제 relay의 첫 private launcher는 venv symlink를 resolve해 잘못된
interpreter의 ModuleNotFoundError로 시작하지 못했다. 기존 중앙 head1을 재확인한 뒤 venv의 lexical absolute 경로로
재개했다. 두 CLI 성공 뒤 private assert가 receipt도 Gap이어야 한다고 오판한 실패는 실제 Accepted/Gap 계약을 읽어
바로잡았다. 제품 receipt나 raw Gap을 수정하지 않았다. 마지막 read-only helper 검사의 잘못된 spec-image 비교도 host
명령 전 거절됐으며 기존 공식 imageID 검증으로 재조회했다. 실패를 수용 성공으로 합산하지 않는다.

신규22건은 실제 localhost TLS의 SNI/Host·CA/hash/hostname·lost response/reopen·redirect/error/404·origin/path·strict
decoder 경계를 검사한다. 최종6파일 관련178/178(206.50초·exit0·실패/오류/건너뜀0·경고2)을 통과했다.
전체5,377건은 수집만(1.24초) 했고 최신 전수 통과가 아니다. DB 시험은 새 `/tmp` fixture만 사용했다.
offline wheel7과 source payload512파일의 SHA 일치를 검증했다. 새 venv 설치·CLI25·새 target image build/import는
이번 증분에서 수행하지 않았으며 선행 v0.246의511파일 결과를 최신512파일 설치 결과로 표시하지 않는다.
Ruff/format828·제품 mypy439·OpenAPI/두 proto·요구268/원본11hash/링크3,046개·인계9문서/534링크·동결45 SHA를
통과했다. SQL001..062와 uv.lock은 기준 commit의 bytes와 같고 보존35DB를 시작하거나 migrate하지 않았다.

## 다음 필수 개발과 시험

P1-O2는 실제 영속 archive의 store identity·owner/권한·설치 projection·backup 책임과 API 재시작 뒤 readback/ACK,
node-side relay/ACK의 재시작, 사용자 실행 전체 source/session/rank/Pod UID 연결과 철회·epoch·현재성을 남긴다.
pilot의 archive config는 비어 있으며 현재 isolated installer도 archive의 account/storage ownership을 명시적으로
거절한다. 기존 `LocalObservationArchive`의 fsync/content-addressed 경로를 재사용하는 설치 계약과 실패/경쟁/복구
시험을 먼저 구현한다. 임시 emptyDir를 내구 archive로 수용하지 않으며 새 storage/PVC 영향은 기존 승인과 대조한다.

P1-O3는 현재 런타임의 실제 독립 allocation/fence 출처와 과거 Unknown의 적격 복구 가능성을 확인한다. NRI 원문·
서명·ACK로 권한을 대신하거나 새 source를 과거 누락 이력에 소급 적용하지 않는다. 그 뒤 same-attempt 비영 usage/
release·원장·Credit, 지원 GPU 다중 노드 학습/추론·진척/ETA/drain, P2 공식 사용자 여정, P3 복구/RC를 수용한다.
첫 배포판은 미완료이며 선택 기능으로 범위를 늘리지 않는다.
