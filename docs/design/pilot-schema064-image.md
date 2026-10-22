# P2 — schema064 보정 image의 실제 반입·CPU smoke 수용

2026-10-22 / 제품 build source `f1f40f35baf0a25617b5dc24801773f2d75ebc2a` / 개발 schema064.
[현재 상태](status.md) · [검증](../evidence/pilot-schema064-image-2026-10-22.json) · [초기 API 공급](pilot-access-supply.md).

후속 [같은 pilot 실제064 전환/제품4 CAS](pilot-live064-upgrade.md)·[검증](../evidence/pilot-live064-upgrade-2026-10-22.json)에서 실제 DB/제품을 이 image로 전환했다. 아래는 image 공급 **당시**의 범위와 제품062 보존 이력이다. 현재 다음 작업은 API-only 초기 공급/같은 설치 사용자 여정이며 완료 image/064 전환을 반복하지 않는다.

## 수용한 것과 남은 것

**보정875 image의 로컬 검증→workstation1 실제 containerd 반입/ref·content 검증→동일 image CPU 실행→임시5개 UID 조건부 정리**를 완료했다. 실제 제품 Deployment4개는 원래 image `local-v0829-authority-5947e17`/UID/spec/Ready 그대로다. 실제 DB는 이번 조회하지 않았으며 마지막 확인 schema062와 개발064를 구분한다. DB migration/check·제품 rollout·중앙 reader 활성화·사용자 API/CLI·GPU/S1/정산·첫 배포판/RC 수용이 아니다.

새 ref는 `gpu-platform-pilot-runtime:local-v0829-schema064-f1f40f3`다. image config ID는 `sha256:85c340494f6cab11123afa68af543319efe2c20515469c89e83a777bec19fa43`, 실제 containerd imported OCI index manifest는 `sha256:da0c7231c0802a9d295a372d52fde183faa4f2057c393ac8c2132428ead7b56f`다. media type은 `application/vnd.oci.image.index.v1+json`이며 amd64 현재 platform content 검증은 별도다. config ID와 manifest/registry digest를 혼동하지 않는다. 이 제품 source는 이후 문서 commit과 별개이며 package 바이트가 같으면 문서 commit 때문에 image를 다시 만들지 않는다.

## 로컬 offline build와 설치물 검사

이미 수용한 wheel7개를 재빌드하지 않았다. 검토된 기존 local base `local-v0350` config ID/amd64·레이어 prefix를 고정하고 공식 `deploy/pilot-runtime/Containerfile`로 network=none/pull=false·새 태그에만 빌드했다. Docker context는 wheels7/release.json/Containerfile뿐이며 source credential/DB 자료를 넣지 않았다. 이전 local 이미지36개의 ref/config ID를 전후 대조해 보존했다. 기존 Dockerfile의 `InvalidDefaultArgInFrom` 경고1은 남겼으며 실제 명시 base/레이어 검증을 통과했다.

공식 `verify_release_runtime_image`는 **전체875 payload·wheel/의존 hash·제품7/의존31/CLI27/runtime import40·pip check**를 검증했다. image Python3.12.14/amd64/nonroot10001:10001·read-only rootfs·cap-drop ALL/NoNewPrivs·host mount0/network none다. 별도 installed import에서 current064·DDL 전 owner gate `migrate_pilot`·중앙 `restricted-serving-reader-v1`·공식 backup capture를 확인했다. 실제 DB에 접속하거나 native/GPU 프로그램을 실행한 검사는 아니다.

- Docker export tar: 314,564,096bytes / SHA `e622f3a81a6a54eacd12fef7bb8df5ca793c35c94ff33dd86643f37b085acb93`.
- gzip: 132,036,842bytes / SHA `d395d0af99b7eb7d7eeaba419f190e5b5db11871c0a39a2e42c71bb3fb062de7`.
- gzip을 풀어 같은 tar hash·단일 manifest의 tag/config ID를 대조했다. 128MiB 전송 상한 이내다. 기존 tar/이미지/원문을 삭제하지 않았다.

## 실제 승인 범위와 실행

기존 승인과 동일한 개발 클러스터·workstation1 UID/boot·system/trial/product namespace UID·주체 `user-25cp2`·기존 toolkit helper UID/image·권한을 현재 다시 확인했다. 임시 import 이름4개 부재와 현재 create 권한을 확인했고 제품4개 UID/spec hash/Ready를 고정했다. 전송 주소는 기존 `10.1.92.1:18766`, 허용 수신자는 `10.1.92.11/32`다. 새 host-level observer·노드 설정·RBAC·GPU 권한은 추가하지 않았다. 개발 호스트의 기본 sandbox Docker/netlink 접근 거절은 효과 전 읽기 진단이었으며 같은 도구의 승인 실행 환경에서 확인했다. 그 이유로 image/import를 재시도하지 않았다.

기존 `materialize_nri_s1_pilot_credentials`·전송 자격 생성·secure-import renderer/dry-run/lifecycle·`verify_node_import`·no-hostPath smoke lifecycle을 재사용했다. source/399 관련 회귀와 정확한 archive SHA를 현재 guard로 대조했으며 과거 adapter의 옛 commit·expired credential·완료 attempt를 실행하지 않았다. 새 attempt/현재 자격은 private0700/0600에만 보관했다. Rancher/DB/권위 key·token 원문 출력/커밋0·issuer/source epoch 회전0이다. 새 전송 TLS key/bearer는 임시 전송용이며 allocation/fence 자격이 아니다.

1. 실제 server dry-run4개는 성공·지속 객체 생성0이었다. 그 뒤 기존 불변 이력과 현재 권한으로 ConfigMap/Secret/NetworkPolicy/import Pod4개를 생성했다.
2. 정확 gzip의 TLS download/ACK를 확인하고 **원래 Popen/server handle의 자연 종료 exit0**를 확인했다. ACK 자체를 import/GPU 반환 권위로 쓰지 않았다.
3. 같은 원래 UID의 importer Pod Running→Succeeded/exit0/restart0와 containerd ref·현재 platform content를 별도로 검증했다. node image store에는 새 후보 ref를 추가했지만 제품/DB/host 설정을 변경하지 않았다.
4. 기존 trial namespace의 smoke Pod1개는 no-hostPath/no-GPU·nonroot·read-only/NoNewPrivs·SA token automount false다. 같은 config ID·marker·Succeeded/exit0/restart0를 확인했다. 원래 UID는 `a324ed59-4442-4fe3-b7a4-4a2998883112`다. CPU import smoke이며 실제 GPU 학습/추론이나 native allocation/fence/source-S1 수용이 아니다.
5. 같은 이력·원래 UID/RV로 임시5개를 정리하고 별도 GET13명령에서 부재·현재 주체/namespace/node boot·제품4 UID/spec/Ready/옛 ref 보존을 확인했다. 실제 image와 원문/자격/계획/journal은 private 보존했다. 정리한 임시 객체는 보존 계획의 명시적 정상 새 실행으로 다시 만들 수 있지만 옛 완료 이력의 자동 재생성/foreign 채택은 금지다. API 부재는 이 임시 객체의 논리 정리 증거일 뿐 물리 반환/fence가 아니다.

빌드 단계 `image-result.json`의 node_import/rollout=false는 당시 불변 결과로 유지한다. 후속 실제 반입·CPU 수용은 별도 node-import/cleanup 증거다. 이번 managed DB·제품 Secret/exec/schema·원장/Credit/Unknown 재조회·새 dump/DDL/제품 rollout·원래 workload 중지·DB35 접촉은0이다. 임시 전송 Secret CREATE/정리와 제품 Secret 무변경, 기존 helper의 bounded containerd 검증 exec와 제품/DB exec를 구분한다. Unknown/Credit/slot을 SQL/timeout/새 tenant/source로 해제하지 않았다.

## 관련 회귀·보존·재현

고정 source3974에서 기존6파일 **399수집/399 call/399통과**·1197phase·JUnit124.432초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source 전후 동일·새 `/tmp/g102t.nkuwcrv8` fixture pidfile0이다. image/install/CAS/projection/DDL 전 owner/이전 import의 기존 사례이며 신규 TEST0·제품 코드0이다. 실제 native image/반입·CPU와 합성 TEST 응답·LOCAL TLS/새 /tmp DB를 구분한다. 전체 프로젝트 수집/실행0·과거 통과 수 합산0이다.

원래 명령/collection/phases/JUnit/terminal은 `/tmp/gp064-image.fKRBDHk2/final`에, build/runtime smoke/export는 `image-current`, 실제 preflight/transfer/import/CPU/cleanup/postcheck는 `supply`에 있다. private 감사 `/tmp/gp064-image.fKRBDHk2/audit-result.json` SHA `4ac0cc9044c66dec28d1f50c01a9d9cf69e8e525492451a45b7db46c5138ee4a`·133참조다. SQL001..064/uv.lock/원본11/동결45·도구161·직전 감사130참조를 보존했다. 옛 source guard/완료 원격 attempt/서버 handle을 현재 HEAD에서 재실행하지 않는다. 다음 단계는 보존된 ref·manifest·release.json/receipt를 현재 대상과 다시 대조해 쓴다.

## 다음 필수 개발·시험

**보정 image 공급은 완료했다.** 다음은 같은 pilot의 전환 시점 source/backup 현재성·실제 DB-owner/분리5역할·쓰기 영향/원복 접근을 대조한 뒤, 이 image의 공식 **migrate→같은 원래 bootstrap 필요 시 멱등 재생→check**로 실제062→064를 수용하는 것이다. 임시 관리 입력을 쓰더라도 원래 DB/TLS/DSN·bootstrap ID/tenant/그룹·Credit을 보존하고 기존 Secret/worker를 먼저64로 바꾸지 않는다. 정상 전환과 부분 prefix/응답 유실/원래 Job 재조회·재시작을 기존 이력/현재 owner gate로 다루며 직접 SQL/새 DB/새 프로젝트로 우회하지 않는다. 완료 백업/복원을 이유 없이 반복하지 않되 실제 freshness 차이가 있으면 같은 승인 목적지·새 출력으로 보호를 갱신한다.

이후 공식 Secret/네 Deployment CAS rollout·역할/current064 보존→API-only 초기 공급의 실제 immutable Secret/API CAS/native verify→같은 설치 중앙 reader/provider·LWS UID chain·공식 사용자 API/CLI 요청/승인/발급/조회/거절/철회·제품 재시작이다. image 반입을 제품 rollout으로 표시하거나 완료 image build/전송/OS/reader 인증을 반복하지 않는다. P1 원래 S1/독립 물리 증거/GPU/LWS 비영 중앙 정산·다중노드, P3 고정 장애·외부 key/epoch 회수/복구·custody/실제 RPO-RTO·최종 안정 전체 회귀와 첫 배포판은 남는다.
