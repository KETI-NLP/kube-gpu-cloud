# 같은 독립 설치의 양 노드 host 공급 수용 — v0.582

기준 `94bca48` / schema062. [같은 설치·Ready13](independent-scope-recovery-v0581.md)의 **이미 준비한** v6 capsule을 재사용했다. [검증](../evidence/independent-host-acceptance-v0582-2026-10-12.json)은 실제 host 설치와 로컬 회귀를 구분한다. 제품은 같은 v0580/imagev0.579/source03df041이며 제품 코드·SQL·회계기·새 scope·재빌드는 추가하지 않았다. 첫 배포판은 미완료다.

## 승인 범위와 실제 변경

원래 cluster/node UID·boot/helper·system namespace UID/PSA·제품4 Deployment UID/full spec/Ready·API Pod/Secret·installed TLS CLI의 같은 scope Ready13을 먼저 확인했다. 기존 승인인 hostPID·Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW 정확한 `/var/lib/gpu-platform` 안에서만 수행했다. container privileged/hostNetwork/SA token/GPU 요청은 없고 deny-all 정책·시간·CPU/memory·emptyDir 크기를 제한했다. 같은 범위의 승인을 다시 요청하지 않았다.

AMD workstation1와 ARM spark-6bd6 각각 원래 UID의 installer Pod에 capsule/공식 installer를 stdin으로 공급했다. 독점 생성·nofollow·mode600·fsync·bytes/SHA를 대조하고 공식 installer를 **한 번씩** 실행했다. 신규 불변 prefix는 `/var/lib/gpu-platform/runtime-pilot-a33daf4d0c718a920583f3d92abee506`이다. 새 Python/파일 공급은 실제 host 변경이며, 원래 runtime/default route/kubelet/source/key의 변경은 아니다.

양 노드에서 offline wheel7/payload708/CLI27·manifest 포함46파일·현재 module SHA·source-bound whole/daemon/shim·config dump·FD 없는 frontend exit2를 실제 설치에서 읽어 검증했다. layout29디렉터리와 CNI config/ELF6개를 새 prefix에 준비했다. 원래 user/pause archive는 새 설치 verifier로 RO 검증했으며 새 user archive 복사/pull/import/실행은 없다. daemon·CNI·kubelet signal·GPU 실행·새 route leaf·source/key 등록은0이다.

## 현재 CNI 자격과 이력 보존

최초 host guard는 외부 회전된 Calico credential SHA가 과거와 다르므로 양 노드 모두 변경 전에 거절했다. 원래 config/ELF·credential inode/device/owner/mode/size·CA·Service/Canal SA UID를 보존한 채 실제 native CA/TLS SelfSubjectReview에서 원래 `system:serviceaccount:kube-system:canal`을 확인했다. **그 credential의 기대 SHA만** 현재 검증 값에 맞췄다. credential 원문을 출력·export·복사하거나 다른 identity/config 조건을 완화하지 않았다. 설치 전후 원래 자격 SHA/inode와 새 CNI 복사본을 독립 읽기로 확인했다.

옛 prefix AMD19/ARM15·source 파일371/112·원래 native key2/노드·역사적 서명/SQLite·archive·closed frame을 보존했다. source13/4나 닫힌 FD/owner를 새 DB의 권위로 채택하지 않았다. source8는 아직 새 API에 등록하지 않았고 새 중앙 raw/session/link/usage/ledger는0이다. 실제 설치·CLI·archive·registration/ACK 준비를 allocation/fence/물리 반환으로 승격하지 않는다.

## 실제 정리·최종 중앙 확인

임시 Pod2·NetworkPolicy2만 원래 UID 조건부 DELETE했다. Pod 실제 부재 뒤 정책을 정리하고 original RO helper에서 설치 readback 동일·stage empty를 확인했다. prefix/원문/PVC/키와 기존 두 pilot을 보존했다. 이것은 임시 설치 객체 정리이며 GPU 반환 증거가 아니다.

최종 installed TLS CLI는 같은 Ready13을 반환했다. current GET은 scope11 원래 UID/desired projection과 제품4 원래 Pod UID/Ready/restart0·Secret·node boot/helper를 확인했다. native DB verify-full/password **REPEATABLE READ, READ ONLY**는 Failed/Done command2와 기존 scope1/객체11·workload/group/예약/hold/authority/session/원문 link/계량/정산/usage/ledger0을 확인했다. 이전 v0457의 ApiAbsent·Unknown hold180·CreditExposureUncertain409·등록2+6/원문/계량/usage/ledger0도 그대로다. SQL reset·timeout/Unknown 예산 해제·새 project 우회는0이다. v581의 SSR2/SSAR15를 이번의 새 시험으로 합산하지 않았다.

## 로컬 시험·실패 기록

기존 관련4파일 `test_runtime_pilot_inputs`, `test_runtime_allocation_material`, `test_runtime_release_material`, `test_runtime_node_parent_stop`에서 **311 수집/실행/통과**, failure/error/skip0·경고2·동일 source·collection/JUnit literal ID exact다. 신규 시험은0이며 기존 실패/재시작/material 보호의 회귀다. 전체583파일 **16,787 수집만/전수 실행0**이다. 새 `/tmp` PostgreSQL fixture는 종료됐고 보존35DB 접촉0이다.

초기 CNI/이전 issuer wrapper의 모드 인자 누락은 원격 효과 전에 실패했다. 최종 harness는 timestamp/node resourceVersion까지 동일하다고 기대해 읽기 전에 거절했으며, 그 두 가변 관찰 필드만 분리하고 UID/boot/spec/Secret/current 핀을 유지했다. 초기 거절 원문은 private 증거에 보존하고 설치 재시도·재CREATE·전수 통과로 해석하지 않는다. SQL/lock63·원본11/frozen45/native70·source1,539·직전50증거/private9,092를 해시로 보존했다.

## 다음 필수 개발·시험

**이 설치/Ready13/이미 설치한 a33 prefix를 그대로 사용한다.** 다음 P1-O3는 fresh 독립 native source8/NRI/publisher를 같은 v0580 API/TLS에 연결하는 것이다. 이전 source ID/history를 새 DB에 backfill하지 않는다. 예약 전 original live custody→실제 raw/headACK·응답 유실/재전송/재시작/current→지원 GPU·독립 반환/기존 중앙 비영 정산·다중 노드를 수용한다. 이후 같은 설치 P2 공식 사용자/제한 자격/복구→P3 fault/backup/restore/운영/RC/최종 전수다. 또 새 설치/scope/capsule 재빌드·선택 기능·같은 승인 질의로 대체하지 않는다.
