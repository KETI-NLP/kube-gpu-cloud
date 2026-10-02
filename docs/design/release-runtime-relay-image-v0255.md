# v0.255 관측 relay 보정을 포함한 offline 후보 image 검증

2026-10-02 KST, 기준 `068ec20`, DB schema062다. [v0.254 ACK와 witness 보정](observation-outbox-concurrency-v0254.md)을
포함한 로컬 후보 image v0.254를 공식 offline recipe로 빌드·검증했다. 기존 rollout에는 이 release만 명시적으로
추가했다. [증거](../evidence/release-runtime-relay-image-v0255-2026-10-02.json)와 [현재 상태](status.md)를 따른다.
새 artifact는 개발 호스트에만 있다. 실제 노드 반입·제품 rollout·자격 복구·영속 archive·GPU 정산 수용은 아니다.

## 기존 경로와 배포 계약

공식 Containerfile과 기존 cached base v0.235를 재사용한다. base config ID는
`sha256:4b9fbd375c372df0c2f221fb0dcf65c8b346acf9ed57cfd77d006dbe30c8b7eb`이며 전후 동일하다.
새 config ID는 `sha256:6b07e49685215e691937a65a3f195b9bfe62e7d27880eaf9681b37f60c09ebcb`다.
base14 layer가 후보17 layer의 exact prefix이고 기존 image/tag를 덮어쓰지 않았다. RepoDigests=[]이며 local config ID를
registry manifest digest로 표시하지 않는다. label v0.254/source revision068ec20은 제품 payload의 기준을 나타낸다.
이번 rollout script 변경은 image에 복사되는 package가 아니며 최종 package bytes는 그대로다.

`update_release_pilot_runtime.py`는 v0.254만 추가 허용한다. image ID·manifest·current target/subject·UID/boot·Secret/
Deployment 전체 CAS와 비자격 자료 보존은 그대로다. v0.255나 임의 버전·newline 입력은 계속 거절한다. release
allowlist는 실행 승인이나 이미 반입된 image의 증거가 아니며 실제 current 권한 재검사를 대신하지 않는다.
새 protocol·테이블·회계기·authority와 Unknown 해제는 없다.

## 실제 로컬 빌드와 검사

새 `/tmp/gp255.6UtNhS/image-context`에 lock/cache로 wheel7을 offline 빌드했다. source/data512파일과 wheel의 bytes,
공개 wheel hash manifest를 대조한 뒤 network=none/pull=false로 빌드했다. context의 release.json은0600을 유지하며
image의 공개 manifest 사본만 기존 recipe에 따라0644다. context에는 자격·kubeconfig·DB 자료를 넣지 않았다.

기존 공식 설치 검사기로 exact image를 network-none/read-only/non-root10001:10001/cap-drop ALL/no-new-privileges/
host-mount0에서 검사했다. 설치 payload512·wheel7·release manifest·CPython3.12.14/x86_64·dependency31/pip25.0.1·
pip check·CLI25 help가 일치했고 입력은 마지막에 다시 대조했다. NRI import2의 sqlite/crypto/ssl 진입점도 통과했다.
third-party 설치 파일 전체 hash·취약점/license 수용이나 fresh venv/P2 전체 여정은 이번 검사 범위가 아니다.

같은 config ID에서 synthetic receipt/archive bundle을 쓰는20개 relay를 추가 실행했다. container-private16MiB tmpfs만
사용하며 network/host mount/중앙 DB/GPU/runtime socket은0이다. native SQLite의 ACK1·witness1·reopen/raw 보존과
remote I/O의 transaction 부재를 확인했다. 이 local image 실행은 pytest 합계에 넣지 않으며 실제 중앙/PVC witness로
표시하지 않는다. 임시 probe 원문과 SHA는 private 검증 자료에 보존하고 제품 사용자 여정의 의존성으로 만들지 않는다.

offline tar282,827,776bytes와 gzip120,623,728bytes의 SHA·saved config ID/tag를 대조했다. 기존 compressed134,217,728bytes
한도를 늘리지 않았다. 파일은0600이며 전송 listener·TLS download·containerd import·CPU smoke·rollout은 시작하지 않았다.
Docker build의 명시 base가 필요한 InvalidDefaultArgInFrom 경고1은 남지만 전달한 cached base 빌드는 성공했다.

## 실패와 관련 시험

첫 관련 launcher는 없는 test filename을 지정해 실행0이었다. 올바른5파일의 제한 sandbox 실행은165통과·1실패·3오류로
새 PostgreSQL fixture start/stop에서 실패했다. 해당 원본 log의 정확한 OS errno는 확보하지 못했으므로 EPERM 실측으로
단정하지 않는다. 같은 소스·같은5파일을 허용된 새 `/tmp` fixture로 실행한 최종 결과는169/169·23.15초·exit0·
실패/오류/건너뜀0·경고2다. 변경 후 formatter 경고도 보정했으며 초기42통과와165통과는 최종 합계에 더하지 않는다.

신규9건은 v0.254의 schema062/archive·Secret 비자격 입력 보존, 응답 유실/멱등 재개·마지막 foreign target의 쓰기 전
거절·쓰기 사이 subject/boot/namespace drift 거절, unreviewed/newline version 거절이다. 기존 실패/경쟁/재시작 시험을
그대로 사용하고 합성 runner를 실제 rollout으로 표시하지 않는다. 전체5,647건은 수집만1.46초이며 전수 실행이 아니다.
제품 mypy439·변경 script scoped1·Ruff/format834·OpenAPI/두 proto·문서·보존 검증은 증거를 따른다.

## 유지한 실제 경계와 다음 필수 작업

이번 실제 cluster/DB/Secret·host/GPU 접촉과 Unknown 변경은0이다. 마지막 제품 v0.244·노드 image v0.248 조회는
이전 이력이며 새 건강 확인이 아니다. SQL001..062·uv.lock·원본11 hash·동결45와 보호 source/key/outbox를 유지한다.
보존35DB는 시작하거나 migrate하지 않았다. actual 자격/API CA·전체 client trust/custody 복구와 별도 storage/API
변경의 승인 응답은 계속 대기다. 새 image나 로컬 검사를 사고 복구 완료로 표시하지 않는다.

다음은 승인된 current 대상/route에서 공식 자격 복구와 TLS/역할·client trust/custody·제품 복귀를 수용하는 것이다.
승인된 반입 범위는 fresh 환경/권한/disk/helper를 재검사해 새 artifact의 TLS-ACK→node ref/content→GPU0 smoke/known UID
정리로 이어가며, 제품 rollout에는 실제 회복과 동일 manifest/CAS/readiness/멱등 증거가 필요하다.
별도 승인 후 영속 archive/PVC·raw witness·same-store API 재시작, 실제 노드 ACK·전체 사용자 source/currentness,
O3 독립 allocation/fence·same-attempt 비영 정산·지원 GPU·같은 설치 P2 사용자 여정·P3 배포/복구/RC를 완료한다.
