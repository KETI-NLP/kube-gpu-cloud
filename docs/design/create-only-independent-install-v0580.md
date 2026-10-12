# 공식 create-only 도구와 독립 설치의 실제 수용 — v0.580

기준 `03df041` / schema062. [노드별 authority 연결](node-authority-bindings-v0579.md)의 고정 제품을 이미 승인된 기존 pilot 보존·독립 설치에 공급했다. [증거](../evidence/create-only-independent-install-v0580-2026-10-12.json)는 제품 imagev0.579/source03df041와 운영 도구/기록 v0.580을 구분한다. 첫 배포판·실제 GPU/정산 완료가 아니다.

## 공식 설치 계약

`scripts/install_release_pilot_bundle.py`는 기존 renderer·현재 Kubernetes subject/cluster/namespace UID·권한 검사와 private immutable SQLite history를 재사용한다. 별도 회계/권위/DB schema를 만들지 않는다. `--bundle/--bundle-sha256/--history/--target/--kubeconfig/--expected-subject/--preserve-namespace NAME=UID/--phase`를 명시한다. history는 기존 owner-private0700 디렉터리이며 credential/phase 파일은 private·nofollow·bounded 읽기다.

receipt·모든 phase bytes·허용 kind/namespace·중복 JSON/key/object를 네트워크 전에 검증한다. Secret/ConfigMap data는 정확히 같아야 한다. Kubernetes의 명시 VolumeMount.readOnly=false 생략만 기존 비교 규칙대로 허용하고 security false·추가 container·readOnly=true는 허용하지 않는다. CREATE-only이며 patch/delete/foreign adoption/RBAC grant는 없다. trial namespace/default-deny 두 객체는 같은 공개 Installer API와 표준 kubectl로 준비하고 제품 phase는 공식 CLI로 실행했다. 제품 실행/DB 수정용 개인 driver가 아니다.

single flock·기존 immutable scope/events·hash chain을 유지한다. server dry-run 뒤 내구 CreateIntent→CREATE→원래 UID/exact readback→Created다. 응답 유실 시 원래 session/body·current 권한·원래 intent의 exact 객체만 확인한다. intent가 있는데 GET 부재면 **CreateOutcomeUnknown**으로 멈추고 자동 재발행/삭제하지 않는다. 완료 replay도 현재 subject·CREATE 권한·namespace/원래 UID/spec를 재심사한다. 같은 bundle에서 migrate→DB-owner bootstrap→check의 원래 Job/Pod·owner·exact spec/image·terminal0가 있어야 다음 단계로 진행한다. 실패 Job을 timeout/이름 재사용으로 재생성하지 않는다. 성공 기록은 GPU/fence/회계 권위가 아니다.

credential pin은 dev/inode/size/mtime_ns/ctime_ns를 사용한다. 자신의 읽기가 바꾸는 atime을 credential 교체로 오인하지 않는다. 실패 kubectl 출력은 private0600 로그로만 보존하고 CLI는 알려진 로컬 코드/phase만 출력한다. bearer/key/Secret/DSN을 공개 출력하지 않는다.

## 실제 설치·보존

두 기존 pilot(v0235/v0457)·원래 node UID/boot/Ready/helper와 Rancher subject user-25cp2를 확인했다. 새 product `gpu-platform-pilot-release-v0580` UID `e34a1ccf-4afa-4200-ab54-66fa58582259`와 trial v0580만 생성했다. 별도 PostgreSQL5Gi/DB·archive1Gi PVC·새 DB/API/OIDC TLS/자격/tenant/Credit graph·ServiceAccount·API/worker3개·정책이다. 신규 RBAC/host observer/native/GPU/source epoch 변경0이다. 기존 DB·Unknown을 새project/같은DB로 우회하지 않는다.

고정 source03df041의 wheel7/payload708·의존성31/CLI27을 network-none/pull=false로 검증했다. 새 imagev0.579(config ID `29fa55cf…`, registry digest 아님)를 승인된 TLS10.1.92.1:18766/workstation1에 exact bytes/hash로 전송했다. 원래 import Pod terminal0·containerd ref/content READY·CPU-only smoke를 수용했다. 이전 image/base/refs를 보존했다. 전송 서버 원래 Popen은 terminal0이다. 임시 import4와 CPU smoke1은 원래 UID 조건부 정상 정리했고 이미지/원문/키/설치/PVC는 보존한다. API 부재를 GPU 반환으로 쓰지 않는다.

세 새 Job(migrate/bootstrap/check)은 원래 Pod에서 exact image/spec·terminal0다. 제품4 Ready/restart0·설치 module13 SHA·정확한 TLS leaf/SNI/live/ready200·분리 DB5역할 schema062·native TLS/password READ ONLY·실제 installed gpuctl 운영자/사용자 whoami를 수용했다. /dev/shm 임시 credential leaf2는 finally 제거했다. 새 중앙 workloads/group/reservation/hold/authority/usage/ledger0·Credit enabled다. 이는 실제 GPU를 실행한 증거가 아니다. 시험 issuer는 제공자 선택이나 외부 production OIDC 수용이 아니다.

두 기존 pilot의 선택16자원 UID/전체 spec/Secret data SHA를 보존했다. 기존 v0457 실제 TLS READ ONLY는 등록2+6·원문/session/link/계량/정산/usage/ledger0·ApiAbsent/Unknown hold180·CreditExposureUncertain409다. 신규 시험은 별도 DB에만 수행했고 보존35DB 접촉0이다. 기존 host570/source13·4/원문과 v579까지48증거/private8,399·SQL001..062/uv.lock·원본11/frozen45/native70/역사적 signed receipt·SQLite를 해시 보존했다.

## 시험·남은 필수 작업

최종 관련4파일 **78 수집/실행/통과**·신규31·JUnit51.868초·동일 source/collection-JUnit literal ID exact·fail/error/skip0·경고2다. 전체583파일 **16,775 수집만/전수 실행0**이다. 새 /tmp PostgreSQL 종료·정적/문서/OpenAPI/CRI/diff7 검증이다. 예비24/24/25와 존재하지 않는 TEST 파일명 exit4/실행0는 보존하고 합산0이다. 신규31은 응답 유실/현재 권한 철회/UID/spec/lock 교체·unknown no-retry·single writer/불변 이력·phase/Job 순서·Pod owner/spec/image/exit·private 오류 보존을 확인한다. 합성 Kubernetes/DB 양성은 실제 권위가 아니다.

CPU smoke의 첫 DELETE는 reply만 내구 기록했고 즉시 receipt/잘못된 Observe는 거절됐다. 기존 Delete reconciliation에서 같은 UID API 부재를 확인해 **추가 DELETE 없이** cleanup을 완료했다. 이를 테스트 실패나 GPU 반환으로 합산하지 않는다. 원래 실패/경쟁/재시작 경계를 완화하지 않았다.

다음 P1-O3는 **이 v0580 설치를 계속 사용**한다. 공식 scope/RBAC·허용 사용자 program/placement·한 coherent host 공급과 독립 native source8/NRI/publisher를 새 API/TLS 목적지에 연결하되 old namespace/source/Unknown을 보존한다. 원래 live custody를 예약 전부터 유지한 실제 raw/head/ACK/retransmission/current→지원 GPU/독립 반환/기존 비영 정산·다중 노드를 수용한다. 준비 완료를 반복하거나 또 새 설치를 만드는 것으로 대체하지 않는다. 그 뒤 같은 설치 P2 공식 사용자/자격/복구→P3 fault/backup/recovery/RC/최종 전수다. managed DB/새 bare host의 완전 disconnected 설치·실제 GPU/반환/정산과 첫 배포판은 미완료다.
