# v0.558 — 양 노드 GPU 소비 코드 공급·같은 source 현재성 연결

기준 `8e9f612` / v0.557 / schema062. [검증](../evidence/runtime-current-gpu-consumer-host-acceptance-v0558-2026-10-12.json). 실제 설치와 source metadata 수용을 GPU 실행·물리 allocation/fence·반환·정산 수용과 구분한다. 검증은 한국 시각 2026-10-11~12에 수행했으며 private 증거의 시각은 UTC다.

## 계약과 현재 설치

제품/시험 source1518 변경0이다. 직전 최종 GPU consumer overlay의 AMD/ARM daemon/shim/frontend ELF6을 그대로 재사용했다. 이번 새 build0이며 과거 다른 소스의 ELF를 현재 pair로 표시하지 않았다. 현재 wheel7·의존31/arch·payload705·whole inventory를 기존 공식 offline v6 capsule/installer에 연결했다. lock export·architecture/glibc·로컬 stage와 AMD fresh wheel-only probe도 검증했다.

새 불변 prefix는 양 노드 모두 `/var/lib/gpu-platform/runtime-pilot-fa84dc54c1e3783e8c11c0f145cade55`다. AMD manifest `96f8e21f93d0835bdc895c8a181f57174ef48d480577ee88a32f40b19e40b22b`, ARM manifest `9c2f195103f044c91c47ee828a0b20cf0b4311504f49b31067e016af97c5442a`를 exact 검증한다. 실제 manifest 값은 검증 JSON이 권위이며 이 문서와 최종 대조한다. 설치 CLI27·전체 payload·layout29/arch·CNI ELF5/config1/arch·원래 key2와 사용자 archive/pause를 검증했다. ELF version/config dump 및 원래 FD 없는 frontend exit2는 실제 daemon/creator/GPU 시작 증거가 아니다. 제품 API/worker image523과 설치한 host source557를 구분한다.

## 원래 CNI 자격의 외부 변화와 현재성

첫 공급 preflight는 양 노드 `/etc/cni/net.d/calico-kubeconfig`의 과거 SHA 불일치로 설치 전에 종료했다. identity(dev/inode/owner/mode)·nlink1·size, 원래 config와 ELF는 같았다. 자격 내용이 왜 바뀌었는지를 추정해 수용하지 않았다. protected API GET의 기존 Kubernetes service와 Canal DaemonSet/service account, 별도 원래 server CA를 대조하고 같은 API에 실제 TLS SelfSubjectReview를 수행해 현재 principal을 인증했다. SelfSubjectReview는 영속 객체 생성·source authority 획득이 아니다.

새 공급 시도는 인증한 현재 credential metadata의 SHA만 새 독립 입력으로 고정했다. 과거 선언/해시 기록은 변경하지 않고 그 당시의 역사적 증거로 보존한다. old credential bytes가 여전히 같다고 주장하지 않는다. 새 bounded 작업 전후에도 새 SHA·원래 identity·config/ELF·CA를 exact 검사했다. credential 원문 출력/복사·자체 회전·CNI ADD/DEL·Calico 설정/RBAC 변경0이다. private scalar parser의 최초 인용 값 거절은 읽기만 수행한 실패이며 성공으로 합산하지 않는다.

## 같은 ID의 공식 source CAS

기존 allocation/launch_fence/independent_deadline/physical_release 네 ID·principal·cluster/node UID·boot·device·capability를 노드별로 유지했다. 공식 material v2 prepare→register→동일 bytes/idempotency replay→새 epoch source 초기화로 새 installed manifest에 연결했다. AMD10→11·ARM1→2 각4다. 새 ID0·native journal key 재생성/회전0이며 기존 중앙 usage/release·원장·Credit/current/CAS/멱등성/불변 이력/원자 회계·감사를 재사용한다.

각 node current/reopen4·정리 뒤 독립 helper TLS/current4가 실제 통과했다. old token HTTP401 각4와 stale CAS expected0 HTTP412 각4·추가 등록 변경0을 확인했다. 옛 AMD 원문287/ARM28의 전체 SHA와 원래 Gap·서명 이력·outbox/head/ACK를 보존했다. 새 material/source 파일28/노드는 retained=ACK0·quarantine/accounting_eligible/release_verified/execution_enabled=false·central session0이다. 등록·빈 ACK·fresh epoch는 실제 allocation/fence·물리 반환·중앙 비영 정산 증거가 아니다.

첫 AMD source preflight는 `FileNotFoundError`로 host exec/CAS 전에 종료했다. 당시 설치의 최종 readback 프로세스가 아직 실행 중이었지만 최초 오류의 정확한 누락 경로는 기록되지 않아 원인을 소급 확정하지 않는다. 같은 설치 handle의 terminal을 확인한 뒤 읽기 준비가 통과했다. 첫 ARM preflight는 private image 비교가 제품까지 치환돼 거절됐고, installer image와 원래 제품 image를 각각 exact 대조해 해결했다. source CAS/host 효과 전의 실패이며 설치·등록 재실행이나 제품 guard 완화가 아니다.

## 실제 영향·정리·보존

효과 직전 protected Rancher FD/subject `user-25cp2`, namespace/node UID·boot/helper, 제품4 UID/spec/Ready·Secret/API·DB Pod와 공식 TLS 사용자 Draft1/placement1/scope5/policy2/Credit를 대조했다. 같은 승인된 격리 system namespace·두 노드에서 installer3cap(SYS_CHROOT/SYS_PTRACE/SYS_ADMIN)·hostPID·AppArmor Unconfined·RO host root·RW exact platform parent만 사용했다. privileged=false/NNP/RuntimeDefault/dropALL·automount/hostNetwork/GPU request 없음이다.

CPU 설치 Pod2·label deny-all 정책2, source Pod2·현재 API service/Pod IP TCP8443-only 정책2를 원래 UID precondition으로 정리했다. 독립 helper가 정리 후 부재·빈 stage·원래 parent/link/layout·old capsule AMD16/ARM12와 새 설치를 검증했다. 네트워크 선언·GET 부재를 enforcement/안전 소거/물리 반환으로 해석하지 않는다. 설치·원문·키·archive/PVC·public CA는 보존했다.

같은 issuer/key/subject의 1시간 fixture token2만 새 `/tmp`에 발급했다. 제품/Rancher/CNI 자격 회전·RBAC/제품 rollout·native daemon/kubelet signal/BPF/GPU/group/예약·수동 SQL·보존35DB 시작/migrate·Unknown/Credit/slot 강제 해제0이다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이며 이후 새 실행에 만료 전 Ready 기록을 재사용하지 않는다. 효과와 독립 current 검증은 만료 전에 완료했다. 공식 사용자/제품 전후 읽기는 그 기록 시점의 보존 증거이지 이후 무기한 current 승인이 아니다.

## 시험·미완료·다음 단계

관련6파일174 수집/실행/통과·신규0·fail/error/skip0·경고2·89.48초·고유 case/같은 소스/collection-JUnit exact다. 전체568파일16,121은 수집만이며 전수 실행0이다. 원래 GPU consumer의 로컬 Go client/TEST store 및 kernel peer 시험을 실제 cluster GPU 증거로 합산하지 않는다. SQL001..062/uv.lock·native70·원본11·동결45·서명 이력과 직전26증거/private3229를 보존했다. 새 `/tmp` PostgreSQL은 종료·자체 잔존0이다.

다음 P1-O3는 설치된557/AMD11·ARM2·원래 CNI/key/archive를 재사용해 현재 scope·권한·UID/boot/source/영향과 독립 actual first-start/native recipes를 확인하고 원래 manager/primary/kubelet lifetime을 retained first whole/Owned 동안 유지하는 것이다. 조건부 원복→실제 CUDA·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 정산/다중 노드가 아직 필요하다. 이어 같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 완료 공급/source FIRST를 반복하거나 선택 기능으로 종료 조건을 늘리지 않는다. 첫 팀 사용 배포판은 미완료다.
