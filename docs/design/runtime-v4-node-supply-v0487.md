# v0.487 — 현재 whole startup v4 공급·두 실제 노드 독립 설치

기준 `a67e832ae27507a90c2ed6195fbc07aee9708a95`/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-v4-node-supply-v0487-2026-10-09.json).
기존 pilot 보존·독립 설치457 기준을 유지한다. 제품 source는 v486 그대로이며 이번은 실제 공급·설치·현재 입력 진단이다.

## 공급과 실제 설치 수용

공식 offline overlay builder로 amd64/arm64 ELF 각3개를 새로 빌드했다.
기존 읽기 전용 Go module cache와 새 private build cache, GOPROXY/GOSUMDB off를 사용했다.
현재 제품 wheel7개는 선언된 기존 backend로 빌드했다. dependency31개/arch·uv·원래 pause image는 SHA 고정 기존 재료다.
새 v6 capsule/pair v3는 전체 payload683/native38/GPCRID05를 묶는다. 역사 capsule/pair/manifest는 바꾸지 않았다.

두 원래 노드 workstation1/spark-6bd6에 기존 공식 installer를 각각 한 번 실행했다.
새 immutable prefix는 `/var/lib/gpu-platform/runtime-pilot-f5c63025256f35df94130d1602902883`이다.
각46파일 SHA/mode/owner·전체683 설치 payload·fresh wheel-only CLI27·startup v4 상수를 실제 설치 Python에서 확인했다.
host/installed Python3.12.3/glibc2.39·native version/config dump exit0·FD 없는 frontend 거절 exit2다.
**daemon을 시작하지 않았다.** native 실행 준비/설치 hash는 allocation/fence/GPU·비영 중앙 정산 수용이 아니다.

각 단계에서 현재 권한·cluster/namespace/node UID·boot·helper UID/container와 제품4 UID/spec SHA/Ready1을 확인했다.
이미 승인된 hostPID/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW exact platform parent만 사용했다.
privileged/hostNetwork/자동 SA token/GPU 요청0·cached Never-pull toolkit·256Mi emptyDir·전용 label deny-all 정책이다.
NetworkPolicy의 생성/metadata는 실제 CNI 격리 수용과 구분한다.
새 설치물과 빈 host stage leaf만 보존하고 primary/RKE2/kubelet/containerd 설정은 변경하지 않았다.

기존 AMD capsule6/272파일·source35 SHA, ARM capsule2/91파일과 원래 mount/pin/partial를 전/후/정리 후 대조했다.
임시 Pod2/정책2를 실제 알려진 UID 조건부로 정리했다. Pod 부재 전 정책은 유지했다.
최종 실제 이름/UID 부재·system Pod0·두 설치 readback 동일·stage empty를 확인했다.
새 영구 prefix2/빈 stage leaf2와 로컬 복구 capsule 원문은 보존한다. 기존 source/history/Unknown은 변경하지 않았다.

## 실제 현재 입력 진단 — 과거 Ready를 재사용하지 않음

기존 source458 선언4개의 build/binding은 여전히 old455다.
기존 build `ad9467ce714293ed08e9f559a3d12e86656ae3a1c06a27680a708bfddda6ce84`와
binding `d8103942674d5d59a00496c95156556f04fbb85dcd4be5d3db7ddd7fa27a5fd2`는
현재 build `f5c63025256f35df94130d1602902883ef6cb242ec77fd395d8123239e5bfcb6`와
현재 manifest binding `78448ceee8c8b50969082cc322f458338385feae3a4fd41d722235793fd3a68d`에 일치하지 않는다.
이는 기존 public 등록 원문의 **host metadata** 대조이며 fresh central catalog 권위를 확인한 것이 아니다.
키/token/outbox는 읽지 않았다. 자동 인수/재바인딩·새 epoch/자격 생성0이다.
다음은 기존 공식 등록 경로의 현재 권한/CAS/불변 이력으로 같은 source의 새 epoch/material을 연결해야 한다.

실제 installer thread의 Effective/Permitted/Bounding capabilities에는 기존 SYS_*만 있다.
제품 `rootful-cni-v1` 실행 선검사가 SETPCAP·NET_ADMIN·NET_RAW 부재로 첫 writable S1 전에 거절했다.
같은 system namespace의 private-network runtime Pod에 이 3권한을 추가하는 범위만 별도로 질문했다. **적용0**이다.
SETPCAP은 bootstrap에서 권한 축소 후 제거하는 제품 계약이다. 기존 SYS/mount 승인을 다시 묻지 않았다.
hostNetwork나 node-global 설정 변경을 이 질문의 승인으로 취급하지 않는다.

현재 설치 API/CLI의 인증된 TLS GET에서 기존 scope `64f17ede-d18e-42d5-9ec4-382f2f68e2fd`는
**Unknown/revision13**이며 TTL은 `2026-10-08T23:52:31.467097Z`에 만료됐다.
36개 불변 이벤트는 Ready→ExpiredCleanupRequested→ObjectUnknown9→ReconcileExhausted를 기록한다.
과거 Ready/revision3을 현재 입력으로 쓰지 않는다. 기존11 object UID는 기록에 유지되며 scope 재생성/TTL 연장/Unknown 변경0이다.
같은 fixture issuer key/kid/subject로 현재 operator token을 메모리에서 갱신해 GET만 실행했다.
비밀은 출력하지 않았으며 임시 token 복사본은 제거했다. 제공자 독립 시험이지 외부 production OIDC 수용은 아니다.

실제 scope-worker의 **원래 설치 TLS 클라이언트**로 `GET /api/v1/namespaces/kube-system`을 실행해 **403**을 확인했다.
이는 제품 `assert_cluster()`의 첫 조건과 일치하며 generic Problem cleanup 이력과 함께 기록한다.
다른 모든 후속 권한 실패를 진단했다고 주장하지 않는다. DB/worker.once/변경0이다.
개발 계정 cluster-owner와 worker SA 권한은 별개다. 기존 bundle은 scope provisioner RBAC를 설치했다고 주장하지 않는다.
다음은 기존 bounded owner/operator 경로로 정확한 identity/lifecycle 권한을 연결하고, 알려진 object UID의 정상 복구를 시험하는 것이다.
광범위 worker grant·cluster-owner 자격의 Pod 복사·임의 SQL·새 tenant/project/scope로 Unknown 우회는 하지 않는다.
scope Unknown만으로 GPU reservation/물리 반환/재실행 차단을 추론하지 않는다.

## 시험·실패·보존

관련11파일 **412 수집/실행/통과**, 단일 고정 source/77.86초·fail/error/skip0·기존 경고2다.
신규 pytest0·v486의 v4 시험42개를 포함했다. 현재 bundled release Go의 실제 **로컬** TEST IO3개도 포함이며 별도 합산하지 않는다.
전체519파일 **14,119 수집만/전수 실행0**이다. installed node pytest/이번 Go race/DB 시험0·새 /tmp PG parent empty다.
node 실제 CLI27/arch는 pytest 수와 별도다. TEST source/native/중앙/lifecycle ports는 실제 GPU/authority 증거가 아니다.

첫 source metadata reader는 전/후 dict 전체 동일 비교에서 실패했다. 원문과 terminal을 보존했다.
동시에 변한 것은 free disk16KiB뿐이며 기존 제품 guard·모든 hash/mode/inode 검사와 2GiB 여유 조건은 세 번 모두 통과했다.
완료된 원문을 별도 읽기 전용 review로 대조했으며 외부 작업 재실행/제품 guard 완화0이다.

제품/scripts/tests1431·native70·SQL001..062/lock63·원본11/frozen45·signed history와 직전 private22 SHA를 보존했다.
보존35DB 접촉0·중앙 usage/release/원장/Credit/current CAS/멱등성/불변 감사 경로 변경0이다.
설계/OpenAPI/descriptor/diff와 변경 검토 후 커밋/깨끗한 tree를 확인한다. 비밀은 private700/로그600에만 보존한다.

## 다음 필수 티켓과 완료 조건

1. **P1-O3:** 현재 scope-worker 403과 만료된 Unknown을 기존 정상 bounded identity/lifecycle 경로로 복구·실패/경쟁/재시작 검증.
   현재 manifest에 같은 source의 공식 CAS 새 epoch/material binding을 연결하고 옛 source 원문/이력을 보존.
   추가 launch 권한의 승인 범위와 당시 환경 대조→fresh original held FD/같은 owner 공식 startup/full packet·actual whole route/RuntimeClass handler·두 arch CNI/NP.
   node-global 활성화가 필요하면 정확한 현재 영향/backup/rollback/authority부터 대조.
2. 같은 독립 설치의 실제 GPU/독립 allocation·fence·physical source/raw/archive/head-ACK/재전송/current/철회·반환→같은 사용자 LWS 비영 기존 중앙 정산/Credit/claim·지원 멀티노드.
3. same-install P2 완전 offline/API·CLI·worker 사용자 권한/거절/철회/실패·복구→P3 운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

공급·v4 두 노드 설치를 다음 미완료 작업으로 반복하지 않는다. 목표 축소/선택 기능 추가/근거 없는 완료율·날짜 없음.
첫 배포판은 아직 미완료다. ACK/metadata/404/Pod/timeout/합성 fixture로 fence·물리 반환·Unknown/예약/Credit/slot을 해제하지 않는다.
