# v0.552 — 현재 offline 설치 manifest와 기존 source 연결

기준 `3a05e34` / schema062. [현재 상태](status.md), [검증](../evidence/runtime-current-manifest-source-acceptance-v0552-2026-10-11.json), [양 노드 설치](runtime-current-offline-host-acceptance-v0551.md), [직전 source9](runtime-coherent-source-current-v0545.md)을 잇는다. 이번은 기존 공식 material v2/source installer의 실제 수용이며 제품·시험 source1504 변경0이다. 별도 source ID·profile·상태 권위·회계기를 만들지 않았다.

## 같은 신원·공식 CAS와 원문 보존

workstation1의 allocation/launch_fence/independent_deadline/physical_release 네 source ID·principal·device·cluster/node UID·boot를 유지했다. 최신 설치 prefix `/var/lib/gpu-platform/runtime-pilot-9c72e6314be6c8ecf355e5361e839bdf`의 manifest `66af990452f3c443e20899be0436d884b9891caf3bf83cfea7d16e355a0c39b8`와 payload703을 원래 guard로 검증하고 공식 CAS9→10에 연결했다. 새 epoch/key/token 네 쌍은 원래 v2 절차로 작성했으며 원문 자격을 export하지 않았다. 원래 native journal 키2는 회전하지 않았다.

각 source에서 prepare→register→동일 bytes·idempotency key replay→FIRST를 한 번씩 순서대로 실행했다. 등록 응답은 replay와 exact 동일하다. 기존 loader의 새 프로세스 current/reopen4와 정리 후 독립 helper의 공식 TLS current4가 통과했다. 이전9 material은 그대로 load되고 이전 token의 API 접근401×4, stale expected revision0의 CAS412×4·등록 변경0을 확인했다. 이 검증은 최신 manifest의 metadata binding이며 물리 allocation·fence 획득이 아니다.

옛 material·source 파일259의 전체 SHA를 전후 검증했다. 원래 Gap·서명 이력·outbox/head/ACK를 새 epoch로 소급 증명하거나 수정하지 않았다. 새 material/source leaf8·파일28은 각각 retained=ACK0·quarantine/accounting_eligible/release_verified/execution_enabled=false·central session0이다. FIRST는 빈 내구 source를 초기화한 것이며 실제 GPU 실행/반환을 뜻하지 않는다. 중앙 usage/release·불변 원장·Credit·현재 권한/CAS/멱등성/원자 회계·감사 경로는 변경하지 않았다.

## 실제 환경·승인 범위·정리

원래 보호 kubeconfig FD와 subject, system/product namespace UID, 실행 전 권한·Ready scope5/만료, 제품4 spec/Ready, API·DB Pod/Secret hash, 양 node UID/boot/helper를 대조했다. 동일 승인된 system namespace의 CPU Pod1과 label ingress-deny/API service·Pod IP TCP8443-only 정책1을 사용했다. hostPID/AppArmor Unconfined·dropALL+SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·privileged=false/NNP/RuntimeDefault·RO host root/RW exact platform parent·bounded emptyDir64Mi·automount=false/Never/hostNetwork=false다. native13-cap으로 확대하거나 host defaults RW를 추가하지 않았다.

원래 UID precondition으로 Pod를 정리하고 부재 확인 뒤 같은 정책 UID만 정리했다. 독립 RO helper가 실제 부재·stage 빈 상태, 옛 capsule16/current layout29/CNI6·원래 key2/user archive inode/full SHA, parent의 원래 pin과 기록된 새 leaf만 있음을 검사했다. 새 capsule/CNI/key/archive 공급0·Calico credential 복사0·CNI ADD/DEL0·native daemon/kubelet 신호/BPF/GPU/group/예약0이다. 부재·Pod 종료·NetworkPolicy 선언 자체를 물리 반환이나 enforcement 증거로 해석하지 않는다. 원문·키·설치물은 보존했다.

같은 공식 TLS API/CLI로 기존 Draft1/placement1/Ready scope5/policy2와 Credit 금액을 전후 읽었다. balance.as_of만 읽기 시각 전진이다. same-issuer/key/subject 1시간 fixture read token2만 발급·제품/Rancher/CNI 자격 회전/RBAC/rollout0·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. 수동 DB/보존35DB/old product API·DB 접촉0이며 기존 snapshot의 old namespace UID GET-only는 구분한다.

## 시험·검토와 미완료 조건

관련14파일 **686 수집/실행/통과**·신규0·fail/error/skip0·경고2·370.09초다. 동일 최종 source·고유 case·collection/JUnit exact이며 material/CAS 응답 유실·경쟁·process loss/재시작·current/권한·source/native 경계·원문 보존 회귀를 포함한다. 전체563파일 **15,989 수집만/전수 실행0**이다. 상세 보존 감사는 [검증 자료](../evidence/runtime-current-manifest-source-acceptance-v0552-2026-10-11.json)에 기록한다. 새 `/tmp` PostgreSQL 종료/자체 잔존0·SQL001..062/uv.lock63·native70·원본11/frozen45·역사적 서명·직전20증거 private2408을 보존한다. 과거 또는 별도 실행의 통과 수를 합산하지 않는다.

source9의 host544 binding 불일치는 같은 ID source10의 최신 manifest 연결로 해소됐다. 그러나 한 retained original manager/primary/kubelet FD lifetime·actual first whole/Owned·ARM source/infrastructure·실제 GPU·적격 반환·비영 정산·멀티노드는 미완료다. 설치된 compiler의 TEST 선언은 actual member 입력이 아니다. 최신 manifest/source를 다시 공급·회전하는 반복 작업 대신 현재 설치물을 사용한다.

다음 P1-O3 개발·시험은 공급된 compiler/CNI/key/archive/source10을 재사용해 독립 actual first-start 입력·원래 caller/native anchor·ARM source/infrastructure·retained original manager/primary/kubelet FD lifetime 및 조건부 원복을 연결하는 것이다. 공식 actual group/Pod selector→checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드를 수용한다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 실행이다. 첫 팀 사용 배포판은 아직 미완료다. 같은 승인 재질의·Unknown/Credit/slot 강제 해제·새 프로젝트 우회·선택 기능/종료 조건 축소는 하지 않는다.
