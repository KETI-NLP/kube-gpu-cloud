# v0.324 — 생성 전 중앙 member 준비와 source 대기 수명 분리

2026-10-05 KST, 기준 `6bfab9d`, DB schema062.
[검증](../evidence/runtime-member-preparation-v0324-2026-10-05.json)을 함께 읽는다.
P1-O3의 독립적으로 가능한 로컬 구현이다. 운영 enrollment 설치기·전체 manager 복구·실제 GPU 수용은 아니다.

## 생성 전 준비의 순환 선행 조건

원래 containerd metadata의 CID와 Pod의 실제 소유 UID/rank를 결합하려면 생성 전 승인된 중앙 자료가 필요하다.
기존 Ready graph는 실행된 두 rank의 running/containerID/imageID를 검사하므로 pre-Create 준비의 입력으로 쓰면
실행하기 위해 실행 완료 관측이 필요한 순환이 생긴다. 중앙에는 그 전에 제출된 원래 LWS UID와 rank template이 있다.

새 `POST /internal/v1/runtime-member:read`는 기존 RuntimePermissionService의 같은 actor/admin·tenant/project·
사용자 submit 권한·현재 immutable intent/plan/policy·desired/generation/deadline·예약/Credit과 같은 row locks를
재사용한다. 새 회계기·권위 provider·key·journal·SQL·의존성·console은 없다. Ready graph 조회는 하지 않는다.
NewAdmission/create의 intent-v2 미준비 spec만 받으며 Owned/custody/과거 profile/extra/반쪽 program은 거절한다.

원래 저장된 compiled manifest의 annotation SHA, namespace, 두 rank layout와 runtimeClass를 대조하고,
원래 group/LWS UID·namespace/node/runtimeClass·해당 leader/worker template와 digest를 반환한다.
이 read는 중앙의 시점별 정책/준비 자료이지 분산 fence나 CID enrollment 승인 아니다. 요청의 Pod UID/CID를
실제 Pod 또는 원래 daemon container store와 대조하는 기능은 아직 없으며 응답이 이를 인증한다고 해석하면 안 된다.
기존 execution/allocation/fence/물리 반환 ceiling은 모두 false이고 DB commit/audit/history/회계 쓰기는 없다.

RuntimePermissionRemote.prepare_member는 기존 pinned AuthorityRemote/operator 자격으로 nonce를 새로 만들고,
I/O 전후 같은 원래 current를 검사한다. 기존 10초 수명/2초 skew bound·exact response schema·request/target/binding/
template digest·독립 target의 namespace/node/runtimeClass를 검사하며 캐시나 양성 fallback은 없다.
호출자는 같은 creation lease와 원래 metadata custody를 보유해야 한다. 내부 객체는 frozen canonical bytes로
저장하고 record마다 복사하며 repr에 template argv/env를 출력하지 않는다. 성공·오류 응답은 no-store/no-cache다.

## source idle polling과 요청 권한의 분리

기존 source accept loop는 메시지가 없어도 member.current를 호출했다. member metadata mutex와 creator lease를
필요로 하므로 준비 중인 lock 뒤에 stop이 갇히거나 중앙 철회가 idle listener 실패로 바뀔 수 있었다.
정확한 기준 commit의 두 원래 모듈로 새 회귀를 실행하여 **lock을 놓기 전 stop 불가**와 **idle 정책 호출**을
각각 재현했다. 첫 초기 negative 실행의 missing-method 계측 오류는 별도 setup 오류로 제외하고,
baseline/current 모두 실제 polling method를 계측한 마지막 두 행동 실패만 재현 증거로 사용한다.

OriginalDaemonOwner의 accept 전후 transport 검사는 같은 process/listener/policy·held daemon/creator handle과
원래 published record/root/directory/hash/inode만 검사한다. idle에서 member mutex/creation lease·central/origin
조회는 하지 않는다. socket accept는 권한이 아니다. Begin/Current/Publish 및 publication은 기존 full current와
같은 member policy 검사를 유지한다. 일반 BinaryName/launch/recovered owner의 기본 full 검사도 그대로다.
이미 accepted한 Finish는 철회 후에도 같은 held daemon을 인증하고 metadata만 drain한다. stop은 accepted
effects를 기다리며 취소/재실행/timeout 해제나 reservation/Credit/Unknown/slot 정리를 추가하지 않는다.

새 barrier 회귀는 준비 mutex가 잡힌 채 idle stop, idle 정책 미호출과 철회된 Begin/publication 거절·원래 record
보존, accepted Finish의 mutex 대기 중 stop/철회 뒤 정상 drain을 검사한다. 이는 구체적 idle 수명 결함의 수정이다.
**v0322/v0323의 병렬 지연/중간 실패 전체 원인을 확정하거나 해결한 증거는 아니다.** RC 부하/지연 재현과
failure-stage diagnostics는 남는다. 권한/current/timeout bound를 완화하여 통과시키지 않는다.

## 검증 수준과 다음 개발·시험

source/JUnit/terminal·실제 통과 수·전체 수집 수·offline 설치 hash는 연결된 검증을 우선한다.
최종 고정 source10의 관련18파일 **수집/실행/통과492/492/492**, 실패/오류/건너뜀0이다. 비중복96/164/232의
terminal exit0·경고2/3/4를 구분한다. 전체352파일8,417은 수집만이다. Ruff/format10·mypy8·fresh offline wheel7/
dependency31/console27·wheel-only26module/561payload·보호63/원본11/동결45/capture/raw를 확인했다.
actual host의 이번 fixture pytest·새 /tmp PG 잔여0이며 무관한 pytest1·무관한 프로세스를 보존했다.
새 member API 시험27과 idle/drain 회귀3은 관련 회귀 안에 포함하며 focused/negative 실행을 최종 합계에 더하지 않는다.
실제 TestClient/auth/UoW/새 /tmp PostgreSQL 및 local kernel/Go↔Python 통신을 실행한다. 중앙 binding/Pod/native
current/creator/OS/BPF/GPU는 fixture이고 root 도착은 기존 TEST tree rename이다. mount syscall/실제 daemon serve/
node 설치/GPU 반환/같은 LWS 비영 정산 수용은 아니다. Go/native/template bytes는 바꾸지 않았으므로 v0323의
race/ELF/upstream 증거는 기존 증거로 참조하고 이번 새 실행 수로 보고하지 않는다.

다음 P1-O3는 원래 daemon container store의 CID/role/sandbox와 현재 실제 Pod owner UID/rank를 이 중앙 준비 자료에
대조해 **같은 기존 member installer**에 연결하는 것이다. incoming CID/labels/응답 ceiling으로 승인하지 않는다.
sandbox/pause와 GPU app의 별도 grouping·권한 및 전체 원래 manager/listener/held handle/custody 수명과 기존
signed bootstrap/journal 복구를 조립한다. 실패/응답 유실/경쟁/재시작/Unknown·RC 부하/지연을 검증한다.
완료한 member 준비 read·idle 분리·receipt/protocol/capture와 동일 승인은 반복하지 않는다.
이어 allocation effect/result/Open·checksummed offline scoped 설치→실제 GPU 전체 반환/같은 LWS 비영 중앙 정산/
다중 노드/진척/ETA/중지/drain→동일 offline P2 공식 API/CLI/worker 여정→P3 장애/upgrade/backup/restore/RPO/RTO·
고정 전체 실행 RC다. 선택 기능으로 첫 배포판의 종료를 미루지 않는다.

이번 actual pilot 접촉/변경·node exec/host privilege/runtime restart·Secret/자격 목적지/GPU/managed DB 변경0,
보존35DB 기동/migrate0이다. local DB는 새 /tmp PG만 사용한다. SQL001..062·uv.lock·원본11·동결45·
historical capture/raw·원래 native와 별도 daemon Go manifests를 보존한다. 실제 시험은 현재 환경/권한/영향/
rollback을 기존 승인과 대조한 뒤 진행한다. 같은 승인 범위의 반복 승인을 요구하지 않는다. 첫 팀 배포판은 미완료다.
