# 최신 제품 이미지의 실제 pilot 갱신

2026-10-06 KST, 개발 증분 v0.350, 제품 payload 기준 `235b910`, config schema062.
[검증](../evidence/release-runtime-candidate-v0350-2026-10-06.json)과 [현재 상태](status.md)를 함께 본다.
실제 API·worker 3개가 v0.259에 머물러 있어 최신 CPU 준비·설치·복원 구현을 사용할 수 없던 배포 격차를
같은 공식 offline image/반입/CAS rollout 경로로 해소했다. 실제 full CPU/native/OS·GPU 수용은 아니다.

## 계약·변경·현재 승인 범위

`scripts/update_release_pilot_runtime.py`의 기존 검토 버전 allowlist에 v0.350만 추가했다. 인접 v0.349/
v0.351·개행 버전은 외부 I/O 전에 거절한다. schema61/62, 전체4대상 선검사, 현재 subject/node boot/
namespace UID 재검사, Secret UID·resourceVersion CAS, 전체 Deployment spec·archive/non-release 보존,
응답 유실 재개·멱등성이 그대로다. 새 회계기·원장/key/journal/SQL·Unknown 해제는 없다.

fresh 현재 상태에서 승인된 subject user-25cp2·cluster/namespace·두 node UID/boot/Ready·같은 helper
신원/읽기 전용 host mount를 대조했다. TITAN RTX(amd64)와 GB10(arm64) capacity1은 allocation/fence
증거가 아니다. 이번 실제 image는 workstation1/amd64 전용이다. H200가 있어야만 하는 시험이 아니다.
개발 host10.1.92.1과 실행 node10.1.92.11을 구분한다. 각 효과 전에 공식 현재 권한을 다시 검사했다.

실제 영향은 기존 containerd image cache 반입, 임시5객체 생성/known UID 정리, 같은 제품 namespace의
Secret release 필드2개와 API·worker3 Deployment 이미지/정상 rolling restart다. 같은 DB/archive PVC
UID·Bound와 archive mount·비release 자격을 보존했다. OIDC v0.236도 유지했다. 새 RBAC/observer/helper
권한·전역 runtime/host 설정·GPU/BPF·자격 회전·직접 DB 연결/migrate·임의 SQL 정산은 없다.
일반 제품 기동/health가 DB를 사용할 수 있으므로 모든 DB row가 불변이라고 주장하지 않는다.

## offline 이미지와 실제 반입

기존 공식 `deploy/pilot-runtime/Containerfile`과 검토된 cached v0.259 base를 network none/pull false로
재사용했다. base config ID와17 layer prefix는 그대로이며 새 image20 layers다. source payload는 정확히
커밋235b910의7 package이고 이번 rollout script/test는 이미지에 포함되지 않는다. config ID는 registry
manifest digest가 아니며 tag만으로 설치 완료를 판정하지 않는다.

- image: `gpu-platform-pilot-runtime:local-v0350`
- config ID: `sha256:b4b88a025124f533a07f608f4f6ef59215b9a62f5ea3f7ff06a767bcbf4a696c`
- 실제 OCI index: `sha256:7832a63300638527840f0a355bb9e48883bbeed4d370ea9a59c8842822487642`
- manifest SHA: `7aff7ed716634a5a8f039d9ad8daaefbacbf65ac4f62a1765d444c2883c2a013`

공식 installed image 검증은 Python3.12.14/amd64·nonroot/readonly/no host mount·7 product wheel·31 고정
dependency·27 console·source-wheel-installed578 payload를 확인했다. 전체 third-party byte SBOM이나
arm64/CUDA ABI 수용이 아니다. tar294,536,192bytes·gzip124,714,933bytes와 SHA는 증거를 따른다.
gzip은 기존128MiB 상한 내에 있고 권한/상한을 완화하지 않았다.

공식 TLS exact-artifact 서버는10.1.92.11/32 하나와420초 상한,18766 port를 사용했다. server dry-run4,
다운로드1·receiver durable ACK·원래 head를 수용했다. `client_received_ack_response_verified=false`는
유지한다. 같은 import Pod는23:18:01 UTC Succeeded/exit0/restart0이며 독립 helper의 ref/content/current
platform ready 검사와 GPU0/hostPath0/비특권 CPU smoke(23:22:07 UTC)를 수용했다. 반입/exit/ACK가
물리 GPU 반환·fence·Credit/slot 권한을 만들지 않는다.

## 실제 API·worker 갱신과 설치 확인

original4 Deployment UID·current Secret UID·2 PVC UID/Bound를 저장하고 공식 image-only server dry-run을
통과했다. apply는23:29:36 UTC, idempotent rerun은23:31:02 UTC terminal exit0이다. 4개 모두 Ready,
exact config ID, restart0이고 apply/rerun의 Deployment·Pod·ReplicaSet 결과가 같다. 멱등 재검증을 실제
response-loss/fault 주입으로 표현하지 않는다. TLS/API CA·비release 자격과 archive 설정은 byte 보존했다.

같은 현재 API Pod와 subject/exec 권한을 다시 확인한 읽기 전용 검사에서 nonroot UID10001·prefix 내
설치 모듈6 SHA가235b910와 같고 `recover_sandbox_preparation`이 존재했다. current Secret CA/leaf를
대조하고 hostname/CA/exact peer certificate 검증으로 `/health/live`, `/health/ready` 모두200을 확인했다.
설치 코드/health는 actual Root sole creator나 whole manager/native/absolute OS 수용이 아니다.
config 선언schema062와 TLS health만 확인했으며 이번에 native DB5역할을 새로 검증하지 않았다.

임시 ConfigMap·Secret·NetworkPolicy·import Pod·smoke Pod5개는 known UID/current access/head CAS로
정리했다. pending DELETE는 같은 journal의 GET 부재로 재확인했고 추가 DELETE하지 않았다. 독립 재검사
이름5 부재·listener0과 server terminal exit0 뒤 owner/type/mode/nlink 대조한 임시 token·bearer·server key
사본3개만 삭제했다. 원본 kubeconfig·image·source/key/outbox·private forensic plan/receipt는 보존했다.
삭제 사본 복구와 secure erasure를 보장하지 않는다. private plan의 자격을 공개/커밋하지 않는다.

## 실패·회귀·증거 한계

새10 param case는 응답 유실 재개·archive/nonrelease 보존·foreign4번째 대상 선검사·권한/boot/namespace
drift·미검토 버전을 시험한다. 고정 source2에서 관련6파일/2shard **202 수집/202 실행/202 통과**,
실패/오류/건너뜀0·원래 terminal exit0이다. 전체375파일 **9,315 수집만**이며 전체 회귀는 미실행이다.
Ruff/format2·mypy1·SQL/lock63·원본11·동결45/native43·역사 signed raw 보호를 확인했다. 같은 fixture
host의 이번 pytest/새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0이며 보존35DB 기동/migrate0다.

첫 private build의 명시 Containerfile 옵션 누락, action case/잘못된 pending Reconcile, 이른 terminal 검사,
scope access helper 누락, 신규 manifest0664, API container 이름 추정 오류는 최초 실패로 보존했다.
manifest는 실제 write 전 거절됐고 원문/inode/SHA 그대로0600만 보정했다. private 진단 adapter만 고쳤고
제품 current/authority/회계 guard를 완화하지 않았다. 이 실패들을 pytest 통과 합계에 더하지 않는다.
unsigned private preflight 파일명 재사용으로 최초 전체 파일 hash는 남지 않았다. BEFORE는 따로 보존한
private rollout capture와 original 공식 authority/journal로 확인하며 재조회 파일은 AFTER다. signed
원문/역사 raw는 덮어쓰지 않았다. private adapter는 제품 설치 의존성/P2 공식 사용자 여정 증거가 아니다.

## 다음 필수 구현·시험과 종료 조건

다음 P1-O3은 **실제 설치 sole creator/source-control 및 정상 CRI 승인 OCI/full installed CPU first**,
독립 native/absolute OS·client/agent/whole manager crash·명시 승인 Root 복원·자연 Begin/Finish/철회/
경쟁/부하다. 현재 OCI digest는 CID 이전에 고정되고 actual original CRI spec은 별도 입력이므로 incoming
spec를 보고 승인값을 채택하거나 fake CID를 쓰지 않는다. 실제 CRI와 제품 계약의 대조/필요한 producer
연결을 먼저 수행하며 이번에는 OCI 부합/불부합 실제 증거가 없다. cold OS 복원 실패도 아직 fail-closed다.
이후 실제 GPU allocation/fence/Open·같은 사용자 LWS 비영 중앙 usage/release·원장/Credit·멀티노드
학습/추론·진척/ETA·중지/drain → 같은 offline P2 공식 API/CLI/worker → P3 실제 장애/upgrade/backup/
restore/RPO/RTO·고정 전체 RC다. 이번 정상 이미지 upgrade만으로 P3 종료나 첫 배포판 완료를 선언하지 않는다.
동일 승인과 완료한 반입을 반복하지 않으며, 새 영향만 기존 승인 범위와 구체적으로 대조해 진행한다.
