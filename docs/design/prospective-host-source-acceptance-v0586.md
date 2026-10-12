# v0.586 — prospective 코드의 양 노드 공급·기존 source ID CAS 수용

기준 소스는 `25ea357e78dc4c0ba0de608d1bd6e61a9d20b322` / schema062다. [v585 계약](nri-prospective-source-v0585.md)의 사전 node pin·CID 이전 prospective parser를 공식 offline 공급물에 포함해 실제 양 노드에 설치하고, 바뀐 producer/build binding만 기존 등록 경로로 갱신했다. [검증 자료](../evidence/prospective-host-source-acceptance-v0586-2026-10-12.json)의 LOCAL/REAL 구분을 우선한다. 새 제품 코드·SQL·회계기는 추가하지 않았다.

## 실제 대상과 승인 범위

같은 `gpu-platform-pilot-release-v0580` / namespace UID `e34a1ccf-4afa-4200-ab54-66fa58582259` / scope `b64558a2-0b06-48d0-9136-7c24c40ddbaf`의 Ready13을 재사용했다. 실제 제품 API/worker는 아직 **image v0.579 / source03df041**다. 개발 기록 v586이나 준비한 image tag를 설치된 제품 버전으로 표시하지 않는다.

workstation1(AMD64/TITAN RTX), spark-6bd6(ARM64/GB10)의 사전 node UID/boot, 원래 gpu-operator helper UID/image, system namespace UID/PSA, 현재 Rancher subject/SSAR, 제품4/Secret/PVC/DB Pod/11 scope 객체를 대조했다. H200 전용 클러스터라고 가정하지 않았다.

이미 승인된 system namespace의 임시 Pod·정책, hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW exact platform parent 조합 안에서 수행했다. installer는 privileged=false·hostNetwork=false·SA token 미탑재·GPU request0·bounded emptyDir/deadline이다. 설치용 deny-all 정책, source 등록용 같은 API IP/8443만의 egress를 별도로 적용했다. 새로운 RBAC/노드 설정/원래 runtime 변경은 없으며 같은 승인을 다시 요청하지 않았다.

## 양 노드 공급과 등록

현재 source의 wheel7/payload709, 노드별 hash 검증 dependency31, 동일 source-bound ELF6을 offline으로 준비했다. 기존 upstream1409/native70을 보존하고 기존 installer로 각 노드에 한 번씩 공급했다. 새 불변 prefix는 `/var/lib/gpu-platform/runtime-pilot-a76232d95f814421419def4b5be26503`다. 옛 root에 hotpatch하거나 과거 ELF를 최신으로 재표시하지 않았다.

실제 설치 readback은 payload709/CLI27/layout29/CNI6·모든 설치 SHA·original archive를 검증했다. private FD 없는 frontend는 기존대로 exit2로 거절됐다. 외부에서 회전된 CNI credential은 원래 inode/mode/config/ELF/CA 및 실제 native TLS Canal principal을 독립 확인한 뒤 **기대 SHA만** 갱신했다. credential bytes 복사/출력·CNI 실행은 없었다.

기존 v583의 source ID8·principal·scope/device를 유지하고, 실제 바뀐 payload/설치 manifest를 binding으로 선언했다. 공식 material/v2 prepare→현재 관리자 register CAS1→2→같은 material/key exact replay→FIRST→current를 실행했다. allocation2/release6, 노드별 독립 source4·key/token/principal4·within-node binding1/전체 binding2다. 새 epoch별 material/source56파일과 공개 CA2를 생성했고 **옛 epoch/key/token/material/raw 파일은 그대로 보존**했다. binding metadata나 빈 FIRST는 native 권위를 부여하지 않는다.

actual 비관리자 original-key replay403·새 key stale CAS412·옛 epoch token GET401을 각각8회 확인했다. actual 등록·epoch를 다시 실행하지 않았으며 current source에는 영향이 없었다. native DB TLS READ ONLY는 각 source의 revision1/2 불변 등록 이력16, audit16, idempotency 응답16·중복0을 확인했다.

원래 helper의 독립 current/SHA 재개방을 임시 객체 정리 전후에 실행했다. 임시 installer Pod4를 원래 UID로 먼저 정리하고 실제 부재 뒤 임시 정책4만 원래 UID로 정리했다. source/key/CA/새 prefix/원문/PVC는 보존했다. 정리는 GPU 물리 반환 증거가 아니다.

## 시험과 증거 수준

고정 source의 host capsule·allocation/release material·FIRST install·existing outbox 재시작·node binding·prospective 관련8파일은 새 `/tmp` PostgreSQL에서 **479 수집/실행/통과**했다. failure/error/skip0·경고2·JUnit240.163초·source 불변·collection/JUnit literal ID 일치를 확인했다. 최초4파일298 통과는 최종479에 합산하지 않는다. 전체584파일16,875는 **수집만/전수 실행0**이며 전수 성공으로 표시하지 않는다. 설계 링크/OpenAPI/CRI descriptor/diff4 정적 검사도 통과했다. 자체 새 /tmp PG는 종료됐고 보존35DB는 접촉하지 않았다.

옛 토큰의 첫 독립 검증은 helper에 없는 installer emptyDir의 transport를 읽어 FileNotFoundError로 실패했다. 원래 코드·로그를 보존하고 별도 검증기가 기존 내구 source.json transport를 읽도록 보정한 후401을 확인했다. 기존 pilot용 token wrapper의 mode 누락은 로컬에서 실패했으며 기존 빈 출력 디렉터리를 재생성하지 않고 동일 issuer의 봉인된 도구로 검증했다. 등록/설치 재시도·partial 채택·안전 조건 완화는 없었다.

실제 중앙 observation source/session/batch/archive·allocation/release session/fact·사용자 group·usage·settlement·ledger는0이다. 기존 두 pilot과 Unknown hold180/CreditExposureUncertain은 유지됐다. SQL001..062와 uv.lock(63파일)·원본11/frozen45/native70·서명 이력·기존 source1541 및 직전54증거/private10,131참조를 보존했다.

AMD image `gpu-platform-pilot-runtime:local-v0586`은 network-none/pullfalse 빌드와 로컬 smoke만 완료했다. config ID `sha256:a850336b0e526adfa06bdc1dc3538a9dafe83644290d60a0cd90f8249f03fe72`는 registry digest가 아니다. gzip130,493,516 bytes·SHA `253c0bbfa4296190d04a785e5d54a0168c6d58f33295ae895fbcfe0085e848cb`이며 **node import0/product rollout0**이다. ARM observer image는 아직 공급하지 않았다.

## 다음 필수 개발·시험

P1-O1/O2/O3는 이 같은 설치/Ready13/a762/payload709/source8 revision2를 그대로 사용한다. 준비한 AMD image를 재빌드하지 않고 공식 import/ref-content/CPU smoke/current CAS 공급에 사용하고, ARM observer image와 현재 NRI stage/runtime을 coherent offline 공급한다. 이미 설치한 root/source ID/epoch를 이유 없이 다시 준비하지 않는다.

예약 전 original live custody→같은 설치 공식 Draft/current placement/admission→actual Submitted/scheduled Pod/member→prospective observer/publisher Ready→first Create/Start/지원 GPU·actual 원문/headACK/응답 유실·재전송·재시작/current→독립 allocation/fence/적격 반환·기존 비영 정산·다중 노드 순서다. 같은 설치의 P2 사용자·제한 자격·복구, P3 장애·backup/restore·RC·고정 source 전수 실행은 그 뒤다.

Missing CID/API404/Pod 종료/합성 fixture/등록/서명/ACK를 allocation/fence/과거 연속성/물리 반환으로 승격하지 않는다. Unknown의 SQL/timeout 해제·새 project 예산 우회·역사 backfill·선택 기능 확대도 없다. **첫 배포판은 미완료다.**
