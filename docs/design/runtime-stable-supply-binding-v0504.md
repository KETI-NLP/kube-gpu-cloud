# v0.504 — 안정된 transition/handoff/SELF 조합의 실제 공급·동일 source 결속

기준 `23608cc` / v0.503 / schema062.
[SELF 계약](runtime-actor-self-custody-v0503.md), [전환/원복](runtime-kubelet-transition-v0501.md),
[fresh FD 인계](runtime-kubelet-handoff-v0502.md)를 기존 공급 경로로 한 번 묶었다.
[검증](../evidence/runtime-stable-supply-binding-v0504-2026-10-09.json), [상태](status.md).
제품/scripts/tests1443·native70·SQL/lock·중앙 회계 코드는 변경하지 않는다.

## 기존 승인과 실제 영향

현재 cluster/owner·system/product namespace UID·두 node UID/boot/helper·제품4 UID/spec/Ready1을 먼저 확인했다.
기존 승인된 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW exact platform-parent만 사용했다.
새 kubelet.conf.d RW·SETPCAP/NET_ADMIN/NET_RAW·hostNetwork·privileged·GPU request는 없다.
첫 배포판에 필요한 설치물 차이와 같은 source의 manifest 결속만 수용한다. 완료 GET-only/identity/worker를 반복하지 않는다.

실제 host 변경은 새 immutable prefix, 기존 bounded emptyDir stage, 새 source/material leaf8이다.
임시 설치 Pod2/label deny-all 정책2, source Pod1/API TLS egress 정책1은 원래 UID 조건부로 정리한다.
정책 생성은 실제 NetworkPolicy packet 격리 수용이 아니다. Pod 부재를 물리 GPU 반환/민감 emptyDir 물리 삭제 증거로 쓰지 않는다.
원래 defaults/containerd/NVIDIA/DB/PVC/old pilot와 mount/pin/parent inventory를 보존한다.

## 실제 공급과 같은 source의 현재성

기존 whole builder·hatchling wheel·v6 capsule·원래 official installer/전체 readback을 재사용했다.
offline ELF6·wheel7·dependency31/arch·원래 lock export/pause image와 full Python payload685를 확인했다.
두 노드에 각각 한 번 설치한 prefix는 다음과 같다.

```text
/var/lib/gpu-platform/runtime-pilot-b6bf4b6da7386e819dcaf6bd689bb139
```

각 실제 installed Python에서 CLI27·payload685·artifact/manifest46·route/transition help·SELF 메서드,
native version/config dump exit0 및 원래 FD 없는 frontend의 무출력 exit2 거절을 확인했다.
정리 후 원래 RO helper에서도 같은 결과였다. help/import는 실제 SELF/whole/GPU 실행 증거가 아니다.
AMD 기존 capsule9/source91·ARM capsule5·원래 stage/pin과 새 prefix를 보존했다.

새 AMD manifest와 동일 source ID4/principal/profile/capability/scope/device를
기존 official material v2/current CAS **revision3→4**로 연결했다.
새 epoch/key/token·정확 replay4·FIRST/기존 loader current reopen4·옛 token401×4·stale CAS412×4를 확인한다.
과거 불변 등록12를 보존하고 신규4를 추가했다. source 등록/등록 감사/등록 멱등 이력은 각각16이다.
독립 제품 gp_api·verify-full TLS·READ ONLY 전후/정리 후 조회로 등록과 회계 경계를 검증한다.
workload/session/fact/usage/ledger/예약/hold는0이며 실제 GPU 실행·비영 정산을 수용하지 않았다.
새 원문/file28·기존91·Gap과 역사적 서명은 보존한다. 새 epoch로 옛 누락이나 물리 반환을 소급 증명하지 않는다.

## 검증 수준

고정 source503의 관련21파일 **985 수집/실행/통과**·신규 pytest0·fail/error/skip0·경고2다.
JUnit478.407초이며 terminal은478.54초다.
SELF44/transition35/handoff49는 이 회귀에 포함하며 이전 통과를 추가로 합산하지 않는다.
전체527파일 **14,429 수집만/전수 실행0**·최종 RC 전수 회귀는 남아 있다.
로컬 실패/경쟁/재시작·pidfd/Go/실제 새 /tmp PostgreSQL과 TEST root/PID1/systemd/HTTP/native 긍정을 구분한다.
로컬 PostgreSQL 종료/fixture parent empty·보존35DB 접촉/시작/migrate0이다.
actual 공급·TLS source CAS가 actual SELF/kubelet 전환·GPU allocation/fence/반환 또는 사용자 정산을 증명하지 않는다.
private `/tmp/gp504.T5gT2UFj`(부모700/기록600)에 원래 intent/terminal/원문/JUnit/source pins를 보존한다.
정리 후 READ ONLY 검토의 첫 parent는 O_EXCL terminal 파일명 충돌로 실패했다. 원래 script/partial log와 도구 traceback 구분을 보존한다.
child terminal은 충돌 전에 기록되지 않아 미확인이다. 새 reviewed driver/output에서 읽기만 다시 검증·설치/CAS/정리 재진입0이다.
공개 증거 생성 첫 검토는 private wheel0644를 거절했다. 원래 도구 오류/관찰 기록을 보존하고 새 wheel의 mode만600으로 교정했다.
wheel/archive bytes와 hash는 변경하지 않았다. 제품 guard 완화·시험 또는 actual mutation 재실행0이다.

## 다음 필수 개발·시험

1. **P1-O3:** 한 node actual 전환/공백/비소유 pass-through/실패 운영 원복·fresh original kubelet/connected primary FD→최초 whole listener를 수용한다.
   새 kubelet.conf.d RW·SETPCAP/NET_ADMIN/NET_RAW·한 node kubelet 재기동/공유 Pod30/42 영향은 아직 적용하지 않았다.
   이 변경분을 기존 승인·현재 권한·원본 backup/rollback과 대조한다. 기존 SYS/mount/RBAC를 재질문하거나 이번 공급/CAS를 반복하지 않는다.
2. RuntimeClass/full native packet/양 arch CNI·실제 NP 격리·지원 GPU/독립 raw/archive/headACK/재전송/current/철회·물리 반환.
3. same-user LWS 비영 기존 usage/release·원장·Credit/claim·지원 멀티노드 학습/추론·진척/ETA/중지/drain/정산.
4. 같은 설치 P2 공식 offline/API·CLI·worker 사용자/권한/재시작 복구→P3 지원 범위/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀.

첫 배포판은 미완료다. 별도 observer/회계기/상태 권위·Unknown 강제 해제·선택 기능/목표 축소는 추가하지 않는다.
