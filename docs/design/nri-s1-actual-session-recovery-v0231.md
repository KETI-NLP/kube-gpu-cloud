# v0.231 actual NRI session 실패 격리와 socket 복구 경계

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-actual-session-recovery-v0231-2026-09-28.json),
[v0.230 lifecycle](nri-s1-live-session-lifecycle-v0230.md)을 함께 본다.

## 실제 pilot에서 확인한 사실

Cluster Owner subject `user-25cp2`, 고정 target digest `91713978…86e7`, workstation1 node UID/boot/runtime과
image config ID `7a969201…933c6`을 매 단계 다시 확인했다. 여섯 fresh CPU LWS/source runner는 각각 사용자 두 rank
결과 뒤 `passed and cleaned`로 끝났다. API 객체는 owner-private lifecycle head CAS와 기록 UID precondition으로
정리했으며 현재 관련 plan 이름은 남지 않았다. Secret/token/private key는 출력·Git·공개 receipt에 넣지 않았다.

실제 API가 NetworkPolicy의 빈 `ingress`와 volumeMount의 명시적 `readOnly:false`를 응답에서 생략하는 것을 발견했다.
요청 의미를 바꾸지 않는 두 필드만 정규화했다. 그 전에 결과가 Unknown이 된 NetworkPolicy와 Job은 재전송하거나
입양하지 않고, operator가 독립 조회한 exact UID를 별도 quarantine intent/reply/absence hash-chain으로 삭제했다.
quarantine receipt는 lifecycle accepted=false이고 회계·allocation/fence 권한을 모두 false로 유지한다.

다음 fresh plan은 source-stage Job까지 actual 성공했다. session native sidecar startup probe 1초가 Python gate 기동보다
짧아 observer가 시작되지 않은 실패, coordinator 최대30초 계약을 넘긴 45초 plan의 fail-closed, 현재 RKE2가 거부하는
`https://kubernetes.default.svc` audience의 HTTP401을 순서대로 확인했다. 최종 manifest는 coordinator20초,
gate command timeout5초와 현재 issuer audience `https://kubernetes.default.svc.cluster.local`을 사용한다. 과거 세 profile은
새 실행 후보가 아니라 이미 생성한 객체의 검증·정리만 가능하도록 exact replay profile로 보존했다.

## 발견된 cleanup 결함과 현재 host 상태

401로 observer가 먼저 실패했을 때 기존 lifecycle은 Pod phase `Failed`만 terminal로 기록하고 session Pod를 삭제했다.
native sidecar coordinator의 deadline 전 삭제가 coordinator를 종료해 durable decision/final receipt와 restore를 남기지
못했다. 이후 독립 read-only host stat은 socket이 원래와 같은 device26/inode2076240이지만 `root:10001`, mode0770인
lease 상태임을 확인했다. API404·Pod 종료·과거 log의 `socket_restored:true`를 실제 복원으로 간주하지 않았기 때문에
이 drift를 발견했다. 새 세션은 original permission CAS에서 `S1SocketLeaseOriginalMismatch`로 차단됐고 그 API 객체도
known UID로 정리했다.

현재 코드에는 다음 fail-closed 경계를 추가했다.

- coordinator는 SIGTERM을 Python interruption으로 전환하고 두 번째 SIGTERM을 무시한 채 같은 immutable plan과
  socket-lease hash-chain에서 bounded restore pass를 재개한다.
- lifecycle은 exact coordinator image/identity/decision/final receipt self-digest와 `socket_restored:true`가 terminal로
  끝나기 전 session Pod cleanup을 금지한다.
- session POST 응답 유실의 exact UID quarantine도 같은 coordinator final restore report 전에는 DELETE를 발행하지 않는다.
- coordinator report는 API/Pod 원문이므로 `socket_restore_verified`를 true로 승격하지 않는다. 독립 same-inode host
  stat/final receipt가 여전히 필요하다.

현재 socket 복구는 미완료다. 필요한 일회성 recovery Pod는 source `8061c8d9-f598-4b7d-b3e7-b39408b20e2a`의 정확한
host child와 `/run/nri/nri.sock`만 mount하고 CHOWN/DAC_OVERRIDE/FOWNER로 기존 durable journal의 CAS restore를
재개해야 한다. token/network/GPU/DB는 사용하지 않고, 복구 뒤 같은 inode root:root0755를 독립 확인한 뒤 Pod를 exact UID
precondition으로 정리한다. 이 root hostPath 영향은 별도 명시 승인을 받기 전 실행하지 않는다. source child 정리도
socket 복구·receipt 보존과 분리된 후속 exact-file/rmdir 작업이다.

## 검증과 비수용 범위

renderer/source/lifecycle 집중 43/43, source identity·socket lease/session까지 직접 관련 113/113이 실제 실행·통과했다
(경고2). Ruff 전체 check, 변경 파일 format, agent1+script2 mypy, compileall과 OpenAPI snapshot을 통과했다. 전체
5,148건은 수집만 했고 최신 전체 실행은 v0.224의 5,070/5,070이다. 보존35DB·managed DB·중앙 usage/release·원장·
Credit, GPU와 물리 allocation/fence에는 접촉하지 않았다.

따라서 actual source stage와 bounded lease 시도는 증거지만 actual session acceptance, runtime synchronization,
socket restore, host-source cleanup, P1-O3/V1/V2 완료 증거가 아니다. 다음 순서는 승인된 exact recovery→독립 socket
원복 확인→현재 source를 포함한 image rebuild/import→fresh LWS/source의 coordinator-final-gated session 재수용이다.
그 뒤에만 raw/head/ACK·Gap/replay/restart를 기존 중앙 settlement bridge에 투입한다.
